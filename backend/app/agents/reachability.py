"""
AegisChain - Reachability Analysis Agent

Determines whether vulnerable dependencies are actually used by
the repository.

This is a conservative first implementation.

Evidence sources:
    - Python imports
    - JavaScript / TypeScript imports
    - package.json usage
    - Rust use statements
    - Go imports
    - Java imports
    - generic textual references

Future version:
    - Tree-sitter AST analysis
    - call graph construction
    - inter-procedural analysis
    - dynamic tracing
    - framework-specific entry point analysis
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

try:
    from backend.app.state.models import (
        Dependency,
        FileInfo,
        ReachabilityResult,
        Vulnerability,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        FileInfo,
        ReachabilityResult,
        Vulnerability,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Source extensions
# ---------------------------------------------------------------------------

SOURCE_EXTENSIONS = {
    ".py",
    ".pyw",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".java",
    ".kt",
    ".kts",
    ".go",
    ".rs",
    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".hh",
    ".cs",
    ".php",
    ".rb",
}


# ---------------------------------------------------------------------------
# Package-name normalization
# ---------------------------------------------------------------------------

def _package_variants(
    package_name: str,
) -> set[str]:

    name = package_name.strip()

    variants = {
        name,
        name.lower(),
        name.replace("-", "_"),
        name.replace("-", "_").lower(),
        name.replace("_", "-"),
        name.replace("_", "-").lower(),
    }

    # npm scoped package:
    # @foo/bar
    if name.startswith("@") and "/" in name:

        scope, package = name.split(
            "/",
            1,
        )

        variants.add(package)
        variants.add(package.lower())

    # Maven:
    # group:artifact
    if ":" in name:

        variants.add(
            name.split(":")[-1]
        )

    return {
        item
        for item in variants
        if item
    }


# ---------------------------------------------------------------------------
# File content
# ---------------------------------------------------------------------------

def _read_source(
    path: Path,
) -> str:

    try:

        return path.read_text(
            encoding="utf-8",
            errors="replace",
        )

    except OSError:

        return ""


# ---------------------------------------------------------------------------
# Import detection
# ---------------------------------------------------------------------------

def _find_import_evidence(
    package: Dependency,
    content: str,
) -> list[str]:

    variants = _package_variants(
        package.name
    )

    evidence: list[str] = []

    for variant in variants:

        escaped = re.escape(
            variant
        )

        patterns = [
            rf"\bimport\s+.*{escaped}",
            rf"\bfrom\s+{escaped}\s+import\b",
            rf"\brequire\s*\(\s*[\"']{escaped}",
            rf"\bimport\s*\(\s*[\"']{escaped}",
            rf"\bimport\s+[\"']{escaped}[\"']",
            rf"\buse\s+{escaped}",
            rf"\bextern\s+crate\s+{escaped}",
            rf"#[^\n]*{escaped}",
            rf"[\"']{escaped}[\"']",
        ]

        for pattern in patterns:

            match = re.search(
                pattern,
                content,
                flags=re.IGNORECASE,
            )

            if match:

                line_number = (
                    content[:match.start()]
                    .count("\n")
                    + 1
                )

                evidence.append(
                    f"Reference to '{package.name}' "
                    f"at source line {line_number}"
                )

                return evidence

    return evidence


# ---------------------------------------------------------------------------
# Dynamic indicators
# ---------------------------------------------------------------------------

def _has_dynamic_loading(
    content: str,
) -> bool:

    patterns = [
        r"import\s*\(",
        r"require\s*\(",
        r"importlib",
        r"__import__",
        r"getattr\s*\(",
        r"Class\.forName",
        r"reflection",
        r"dlopen\s*\(",
        r"LoadLibrary",
    ]

    return any(
        re.search(
            pattern,
            content,
            flags=re.IGNORECASE,
        )
        for pattern in patterns
    )


# ---------------------------------------------------------------------------
# Dependency files
# ---------------------------------------------------------------------------

def _dependency_referenced_in_manifest(
    dependency: Dependency,
    local_path: str,
    files: list[FileInfo],
) -> list[str]:

    root = Path(local_path)

    evidence: list[str] = []

    variants = _package_variants(
        dependency.name
    )

    for file in files:

        if file.category not in {
            "MANIFEST",
            "LOCKFILE",
        }:
            continue

        path = root / file.path

        content = _read_source(
            path
        )

        for variant in variants:

            if variant.lower() in content.lower():

                evidence.append(
                    f"Dependency '{dependency.name}' "
                    f"appears in {file.path}"
                )

                break

    return evidence


# ---------------------------------------------------------------------------
# Analyze one vulnerability
# ---------------------------------------------------------------------------

def analyze_reachability(
    vulnerability: Vulnerability,
    dependency: Dependency,
    local_path: str,
    files: list[FileInfo],
) -> ReachabilityResult:

    evidence: list[str] = []
    call_path: list[str] = []

    root = Path(
        local_path
    )

    source_files = [
        file
        for file in files
        if file.category in {
            "SOURCE",
            "TEST",
        }
        and Path(file.path).suffix.lower()
        in SOURCE_EXTENSIONS
    ]

    dynamic_detected = False

    for file in source_files:

        path = root / file.path

        content = _read_source(
            path
        )

        if not content:
            continue

        import_evidence = _find_import_evidence(
            dependency,
            content,
        )

        if import_evidence:

            evidence.extend(
                import_evidence
            )

            call_path.append(
                file.path
            )

            if _has_dynamic_loading(
                content
            ):

                dynamic_detected = True

    manifest_evidence = (
        _dependency_referenced_in_manifest(
            dependency,
            local_path,
            files,
        )
    )

    evidence.extend(
        manifest_evidence
    )

    # -------------------------------------------------------
    # Strong evidence of actual use.
    # -------------------------------------------------------

    if call_path:

        if dynamic_detected:

            return ReachabilityResult(
                vulnerability_id=(
                    vulnerability.cve_id
                    or vulnerability.advisory_id
                    or vulnerability.package_name
                ),
                status="INDETERMINATE_DYNAMIC",
                confidence=0.70,
                call_path=call_path,
                evidence=evidence,
            )

        return ReachabilityResult(
            vulnerability_id=(
                vulnerability.cve_id
                or vulnerability.advisory_id
                or vulnerability.package_name
            ),
            status="REACHABLE",
            confidence=0.90,
            call_path=call_path,
            evidence=evidence,
        )

    # -------------------------------------------------------
    # Dependency exists but no source use found.
    #
    # Do NOT overstate this as unreachable if the package is
    # transitive or framework-driven.
    # -------------------------------------------------------

    if manifest_evidence:

        return ReachabilityResult(
            vulnerability_id=(
                vulnerability.cve_id
                or vulnerability.advisory_id
                or vulnerability.package_name
            ),
            status="INDETERMINATE_DYNAMIC",
            confidence=0.45,
            call_path=[],
            evidence=evidence + [
                "Dependency is present in a manifest "
                "but no direct source import was found."
            ],
        )

    return ReachabilityResult(
        vulnerability_id=(
            vulnerability.cve_id
            or vulnerability.advisory_id
            or vulnerability.package_name
        ),
        status="UNREACHABLE",
        confidence=0.65,
        call_path=[],
        evidence=[
            "No direct source references were detected."
        ],
    )


# ---------------------------------------------------------------------------
# Find dependency belonging to vulnerability
# ---------------------------------------------------------------------------

def _find_dependency(
    vulnerability: Vulnerability,
    dependencies: list[Dependency],
) -> Dependency | None:

    target = vulnerability.package_name.lower()

    for dependency in dependencies:

        if dependency.name.lower() == target:

            return dependency

    return None


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def reachability_agent(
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

    local_path = state["local_path"]

    results: list[ReachabilityResult] = []

    for vulnerability in vulnerabilities:

        dependency = _find_dependency(
            vulnerability,
            dependencies,
        )

        if dependency is None:

            results.append(
                ReachabilityResult(
                    vulnerability_id=(
                        vulnerability.cve_id
                        or vulnerability.advisory_id
                        or vulnerability.package_name
                    ),
                    status="NOT_ANALYZED",
                    confidence=0.0,
                    evidence=[
                        "Matching dependency was not found "
                        "in normalized dependency inventory."
                    ],
                )
            )

            continue

        result = analyze_reachability(
            vulnerability,
            dependency,
            local_path,
            files,
        )

        results.append(
            result
        )

    return {
        "reachability": results,
        "audit_log": [
            (
                "ReachabilityAgent: analyzed "
                f"{len(results)} vulnerabilities"
            )
        ],
    }