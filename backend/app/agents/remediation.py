"""
AegisChain - Remediation Agent

Generates safe remediation proposals.

Strategies:
    VERSION_BUMP
    CODE_REFACTOR
    MITIGATION_WRAPPER

IMPORTANT:
    This agent creates PatchDraft objects.
    It does not automatically modify the repository.

The QA agent must validate a patch before ReleaseAgent
is allowed to commit it.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

try:
    from backend.app.state.models import (
        Dependency,
        PatchDraft,
        RiskAssessment,
        Vulnerability,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        PatchDraft,
        RiskAssessment,
        Vulnerability,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _identifier(
    vulnerability: Vulnerability,
) -> str:

    return (
        vulnerability.cve_id
        or vulnerability.advisory_id
        or vulnerability.package_name
    )


def _find_dependency(
    vulnerability: Vulnerability,
    dependencies: list[Dependency],
) -> Dependency | None:

    for dependency in dependencies:

        if dependency.name.lower() == (
            vulnerability.package_name.lower()
        ):

            return dependency

    return None


def _find_manifest(
    dependency: Dependency,
    files: list[Any],
) -> str | None:

    ecosystem = dependency.ecosystem.lower()

    candidates: list[str] = []

    if ecosystem in {
        "npm",
    }:

        candidates = [
            "package.json",
        ]

    elif ecosystem in {
        "pypi",
        "python",
    }:

        candidates = [
            "requirements.txt",
            "requirements-dev.txt",
            "pyproject.toml",
        ]

    elif ecosystem in {
        "cargo",
        "crates.io",
    }:

        candidates = [
            "Cargo.toml",
        ]

    elif ecosystem == "go":

        candidates = [
            "go.mod",
        ]

    elif ecosystem == "maven":

        candidates = [
            "pom.xml",
        ]

    for file in files:

        if file.path in candidates:

            return file.path

    return None


# ---------------------------------------------------------------------------
# Version bump
# ---------------------------------------------------------------------------

def _version_bump_patch(
    vulnerability: Vulnerability,
    dependency: Dependency,
    manifest: str,
) -> PatchDraft | None:

    if not vulnerability.patched_version:

        return None

    current = dependency.version

    patched = vulnerability.patched_version

    if not current:

        return PatchDraft(
            vulnerability_id=_identifier(
                vulnerability
            ),
            strategy="VERSION_BUMP",
            file_path=manifest,
            rationale=(
                f"Upgrade {dependency.name} to the "
                f"known patched version {patched}."
            ),
        )

    # -------------------------------------------------------
    # package.json
    # -------------------------------------------------------

    if manifest == "package.json":

        original = (
            f'"{dependency.name}": "{current}"'
        )

        replacement = (
            f'"{dependency.name}": "^{patched}"'
        )

        return PatchDraft(
            vulnerability_id=_identifier(
                vulnerability
            ),
            strategy="VERSION_BUMP",
            file_path=manifest,
            original_code_snippet=original,
            patched_code_snippet=replacement,
            diff=(
                f"- {original}\n"
                f"+ {replacement}"
            ),
            rationale=(
                f"Upgrade npm dependency "
                f"{dependency.name} from {current} "
                f"to a known patched version."
            ),
        )

    # -------------------------------------------------------
    # requirements.txt
    # -------------------------------------------------------

    if manifest.endswith(
        "requirements.txt"
    ):

        original = (
            f"{dependency.name}=={current}"
        )

        replacement = (
            f"{dependency.name}=={patched}"
        )

        return PatchDraft(
            vulnerability_id=_identifier(
                vulnerability
            ),
            strategy="VERSION_BUMP",
            file_path=manifest,
            original_code_snippet=original,
            patched_code_snippet=replacement,
            diff=(
                f"- {original}\n"
                f"+ {replacement}"
            ),
            rationale=(
                f"Upgrade Python dependency "
                f"{dependency.name} to "
                f"{patched}."
            ),
        )

    # -------------------------------------------------------
    # Cargo
    # -------------------------------------------------------

    if manifest == "Cargo.toml":

        original = (
            f"{dependency.name} = {current}"
        )

        replacement = (
            f'{dependency.name} = "{patched}"'
        )

        return PatchDraft(
            vulnerability_id=_identifier(
                vulnerability
            ),
            strategy="VERSION_BUMP",
            file_path=manifest,
            original_code_snippet=original,
            patched_code_snippet=replacement,
            diff=(
                f"- {original}\n"
                f"+ {replacement}"
            ),
            rationale=(
                f"Upgrade Rust crate "
                f"{dependency.name}."
            ),
        )

    # -------------------------------------------------------
    # go.mod
    # -------------------------------------------------------

    if manifest == "go.mod":

        original = (
            f"{dependency.name} {current}"
        )

        replacement = (
            f"{dependency.name} {patched}"
        )

        return PatchDraft(
            vulnerability_id=_identifier(
                vulnerability
            ),
            strategy="VERSION_BUMP",
            file_path=manifest,
            original_code_snippet=original,
            patched_code_snippet=replacement,
            diff=(
                f"- {original}\n"
                f"+ {replacement}"
            ),
            rationale=(
                f"Upgrade Go module "
                f"{dependency.name}."
            ),
        )

    # -------------------------------------------------------
    # Generic version bump
    # -------------------------------------------------------

    return PatchDraft(
        vulnerability_id=_identifier(
            vulnerability
        ),
        strategy="VERSION_BUMP",
        file_path=manifest,
        rationale=(
            f"Upgrade {dependency.name} "
            f"from {current} to {patched}."
        ),
    )


# ---------------------------------------------------------------------------
# Remediation
# ---------------------------------------------------------------------------

def generate_patch(
    vulnerability: Vulnerability,
    dependency: Dependency | None,
    files: list[Any],
) -> PatchDraft | None:

    if dependency is None:

        return None

    manifest = _find_manifest(
        dependency,
        files,
    )

    if manifest is None:

        return None

    return _version_bump_patch(
        vulnerability,
        dependency,
        manifest,
    )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def remediation_agent(
    state: AegisState,
) -> dict[str, Any]:

    vulnerabilities = state.get(
        "vulnerabilities",
        [],
    )

    dependencies = state.get(
        "dependencies",
        [],
    )

    files = state.get(
        "files",
        [],
    )

    risk_assessments = state.get(
        "risk_assessments",
        [],
    )

    # Only remediate vulnerabilities with meaningful risk.
    high_risk_ids = {
        assessment.vulnerability_id
        for assessment in risk_assessments
        if assessment.risk_score >= 40
    }

    patches: list[PatchDraft] = []

    for vulnerability in vulnerabilities:

        identifier = _identifier(
            vulnerability
        )

        if (
            risk_assessments
            and identifier not in high_risk_ids
        ):
            continue

        dependency = _find_dependency(
            vulnerability,
            dependencies,
        )

        patch = generate_patch(
            vulnerability,
            dependency,
            files,
        )

        if patch:

            patches.append(
                patch
            )

    return {
        "patches": patches,
        "audit_log": [
            (
                "RemediationAgent: generated "
                f"{len(patches)} patch proposals"
            )
        ],
    }