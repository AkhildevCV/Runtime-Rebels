"""
AegisChain - SBOM Agent

Responsibilities:
    - Convert normalized dependencies into an SBOM
    - Generate package URLs where possible
    - Preserve ecosystem/license information
    - Produce an internal canonical SBOM

The internal representation can later be exported to:
    - CycloneDX
    - SPDX
"""

from __future__ import annotations

import re
from typing import Any

try:
    from backend.app.state.models import (
        Dependency,
        SBOM,
        SBOMComponent,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        SBOM,
        SBOMComponent,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# PURL generation
# ---------------------------------------------------------------------------

def _safe_purl_name(
    name: str,
) -> str:

    return name.strip()


def _normalize_python_name(
    name: str,
) -> str:

    return name.replace(
        "_",
        "-",
    ).lower()


def _create_purl(
    dependency: Dependency,
) -> str | None:

    name = _safe_purl_name(
        dependency.name
    )

    version = dependency.version

    if not name:
        return None

    # -------------------------------------------------------
    # PyPI
    # -------------------------------------------------------

    if dependency.ecosystem.lower() in {
        "pypi",
        "python",
    }:

        normalized_name = _normalize_python_name(
            name
        )

        if version:

            version = re.sub(
                r"^[<>=~!]+",
                "",
                version,
            )

            return (
                f"pkg:pypi/"
                f"{normalized_name}@{version}"
            )

        return (
            f"pkg:pypi/"
            f"{normalized_name}"
        )

    # -------------------------------------------------------
    # npm
    # -------------------------------------------------------

    if dependency.ecosystem.lower() == "npm":

        encoded_name = name.replace(
            "/",
            "%2F",
        )

        if version:

            return (
                f"pkg:npm/"
                f"{encoded_name}@{version}"
            )

        return (
            f"pkg:npm/"
            f"{encoded_name}"
        )

    # -------------------------------------------------------
    # Cargo
    # -------------------------------------------------------

    if dependency.ecosystem.lower() in {
        "crates.io",
        "cargo",
    }:

        if version:

            return (
                f"pkg:cargo/"
                f"{name}@{version}"
            )

        return (
            f"pkg:cargo/{name}"
        )

    # -------------------------------------------------------
    # Go
    # -------------------------------------------------------

    if dependency.ecosystem.lower() == "go":

        if version:

            return (
                f"pkg:golang/"
                f"{name}@{version}"
            )

        return (
            f"pkg:golang/{name}"
        )

    # -------------------------------------------------------
    # Maven
    # -------------------------------------------------------

    if dependency.ecosystem.lower() == "maven":

        if ":" in name:

            group, artifact = name.split(
                ":",
                1,
            )

            if version:

                return (
                    f"pkg:maven/"
                    f"{group}/{artifact}@{version}"
                )

            return (
                f"pkg:maven/"
                f"{group}/{artifact}"
            )

    return None


# ---------------------------------------------------------------------------
# SBOM generation
# ---------------------------------------------------------------------------

def generate_sbom(
    dependencies: list[Dependency],
) -> SBOM:

    components: list[SBOMComponent] = []

    for dependency in dependencies:

        component = SBOMComponent(
            name=dependency.name,
            version=dependency.version,
            ecosystem=dependency.ecosystem,
            purl=_create_purl(
                dependency
            ),
            license=dependency.license,
        )

        components.append(
            component
        )

    return SBOM(
        format="INTERNAL",
        version="1.0",
        components=components,
    )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def sbom_agent(
    state: AegisState,
) -> dict[str, Any]:

    dependencies = state.get(
        "dependencies",
        [],
    )

    sbom = generate_sbom(
        dependencies
    )

    audit_entry = (
        f"SBOMAgent: generated internal SBOM "
        f"with {len(sbom.components)} components"
    )

    return {
        "sbom": sbom,
        "audit_log": [audit_entry],
    }