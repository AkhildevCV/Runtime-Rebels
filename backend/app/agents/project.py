"""
AegisChain - Dependency Analysis Agent

Responsibilities:
    - Discover dependencies from repository manifests
    - Normalize dependency information
    - Identify ecosystem
    - Identify direct/development/optional dependencies
    - Feed dependency inventory to downstream agents

This agent should use deterministic parsers.

AI is deliberately NOT used for dependency discovery.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

try:
    from backend.app.state.models import (
        Dependency,
        FileInfo,
        ProjectAnalysis,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        FileInfo,
        ProjectAnalysis,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _read_text(
    path: Path,
) -> str:

    try:

        return path.read_text(
            encoding="utf-8",
            errors="replace",
        )

    except OSError:

        return ""


def _load_json(
    path: Path,
) -> dict[str, Any] | None:

    try:

        with path.open(
            "r",
            encoding="utf-8",
        ) as file:

            value = json.load(file)

        if isinstance(value, dict):
            return value

    except (
        OSError,
        json.JSONDecodeError,
    ):
        pass

    return None


# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------

def _parse_requirements(
    path: Path,
) -> list[Dependency]:

    dependencies: list[Dependency] = []

    content = _read_text(path)

    for raw_line in content.splitlines():

        line = raw_line.strip()

        if not line:
            continue

        if line.startswith("#"):
            continue

        if line.startswith("-r"):
            continue

        if line.startswith("--"):
            continue

        match = re.match(
            r"^([A-Za-z0-9_.-]+)"
            r"\s*"
            r"(==|>=|<=|~=|!=|>|<)?"
            r"\s*"
            r"([A-Za-z0-9_.+!-]+)?",
            line,
        )

        if not match:
            continue

        name = match.group(1)
        operator = match.group(2)
        version = match.group(3)

        if operator and version:
            normalized_version = (
                f"{operator}{version}"
            )
        else:
            normalized_version = None

        dependency_type = (
            "DEVELOPMENT"
            if "dev" in path.name.lower()
            else "RUNTIME"
        )

        dependencies.append(
            Dependency(
                name=name,
                version=normalized_version,
                ecosystem="PyPI",
                direct=True,
                dependency_type=dependency_type,
                source_file=str(path),
            )
        )

    return dependencies


def _parse_pyproject(
    path: Path,
) -> list[Dependency]:

    dependencies: list[Dependency] = []

    content = _read_text(path)

    # Basic parser intentionally avoids making TOML parsing
    # mandatory for the first version.

    section = None

    for line in content.splitlines():

        stripped = line.strip()

        if stripped.startswith("["):

            section = stripped

            continue

        if "dependencies" not in (section or "").lower():
            continue

        match = re.match(
            r'["\']?'
            r"([A-Za-z0-9_.-]+)"
            r'["\']?'
            r"\s*=\s*[\"']([^\"']+)[\"']",
            stripped,
        )

        if match:

            name = match.group(1)
            version = match.group(2)

            dependencies.append(
                Dependency(
                    name=name,
                    version=version,
                    ecosystem="PyPI",
                    direct=True,
                    dependency_type="RUNTIME",
                    source_file=str(path),
                )
            )

    return dependencies


# ---------------------------------------------------------------------------
# Node / npm
# ---------------------------------------------------------------------------

def _parse_package_json(
    path: Path,
) -> list[Dependency]:

    dependencies: list[Dependency] = []

    data = _load_json(path)

    if not data:
        return dependencies

    runtime = data.get(
        "dependencies",
        {},
    )

    development = data.get(
        "devDependencies",
        {},
    )

    optional = data.get(
        "optionalDependencies",
        {},
    )

    if isinstance(runtime, dict):

        for name, version in runtime.items():

            dependencies.append(
                Dependency(
                    name=name,
                    version=str(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="RUNTIME",
                    source_file=str(path),
                )
            )

    if isinstance(development, dict):

        for name, version in development.items():

            dependencies.append(
                Dependency(
                    name=name,
                    version=str(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="DEVELOPMENT",
                    source_file=str(path),
                )
            )

    if isinstance(optional, dict):

        for name, version in optional.items():

            dependencies.append(
                Dependency(
                    name=name,
                    version=str(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="OPTIONAL",
                    source_file=str(path),
                )
            )

    return dependencies


# ---------------------------------------------------------------------------
# Rust
# ---------------------------------------------------------------------------

def _parse_cargo_toml(
    path: Path,
) -> list[Dependency]:

    dependencies: list[Dependency] = []

    content = _read_text(path)

    section = None

    for line in content.splitlines():

        stripped = line.strip()

        if stripped.startswith("["):

            section = stripped

            continue

        if section not in {
            "[dependencies]",
            "[dev-dependencies]",
            "[build-dependencies]",
        }:

            continue

        match = re.match(
            r"^([A-Za-z0-9_-]+)"
            r"\s*=\s*(.*)$",
            stripped,
        )

        if not match:
            continue

        name = match.group(1)
        version_expression = match.group(2)

        dependency_type = "RUNTIME"

        if section == "[dev-dependencies]":
            dependency_type = "DEVELOPMENT"

        if section == "[build-dependencies]":
            dependency_type = "DEVELOPMENT"

        dependencies.append(
            Dependency(
                name=name,
                version=version_expression,
                ecosystem="crates.io",
                direct=True,
                dependency_type=dependency_type,
                source_file=str(path),
            )
        )

    return dependencies


# ---------------------------------------------------------------------------
# Go
# ---------------------------------------------------------------------------

def _parse_go_mod(
    path: Path,
) -> list[Dependency]:

    dependencies: list[Dependency] = []

    content = _read_text(path)

    inside_require = False

    for raw_line in content.splitlines():

        line = raw_line.strip()

        if line.startswith("require ("):

            inside_require = True
            continue

        if inside_require and line == ")":

            inside_require = False
            continue

        if line.startswith("require ") and not line.endswith("("):

            line = line[len("require "):]

        if not inside_require and not raw_line.startswith("require "):
            continue

        parts = line.split()

        if len(parts) < 2:
            continue

        name = parts[0]
        version = parts[1]

        dependencies.append(
            Dependency(
                name=name,
                version=version,
                ecosystem="Go",
                direct=True,
                dependency_type="RUNTIME",
                source_file=str(path),
            )
        )

    return dependencies


# ---------------------------------------------------------------------------
# Maven
# ---------------------------------------------------------------------------

def _parse_pom_xml(
    path: Path,
) -> list[Dependency]:

    # XML parsing is kept intentionally simple here.
    # A production parser should use ElementTree and handle namespaces.

    dependencies: list[Dependency] = []

    content = _read_text(path)

    blocks = re.findall(
        r"<dependency>(.*?)</dependency>",
        content,
        flags=re.DOTALL,
    )

    for block in blocks:

        group = re.search(
            r"<groupId>(.*?)</groupId>",
            block,
        )

        artifact = re.search(
            r"<artifactId>(.*?)</artifactId>",
            block,
        )

        version = re.search(
            r"<version>(.*?)</version>",
            block,
        )

        scope = re.search(
            r"<scope>(.*?)</scope>",
            block,
        )

        if not group or not artifact:
            continue

        dependency_type = "RUNTIME"

        if scope and scope.group(1).strip() in {
            "test",
            "provided",
        }:
            dependency_type = "DEVELOPMENT"

        dependencies.append(
            Dependency(
                name=(
                    f"{group.group(1).strip()}:"
                    f"{artifact.group(1).strip()}"
                ),
                version=(
                    version.group(1).strip()
                    if version
                    else None
                ),
                ecosystem="Maven",
                direct=True,
                dependency_type=dependency_type,
                source_file=str(path),
            )
        )

    return dependencies


# ---------------------------------------------------------------------------
# Dispatcher
# ---------------------------------------------------------------------------

def discover_dependencies(
    local_path: str,
    files: list[FileInfo],
) -> list[Dependency]:

    root = Path(
        local_path
    ).resolve()

    result: list[Dependency] = []

    for file_info in files:

        relative_path = Path(
            file_info.path
        )

        path = root / relative_path

        name = path.name

        if name == "package.json":

            result.extend(
                _parse_package_json(path)
            )

        elif name in {
            "requirements.txt",
            "requirements-dev.txt",
        }:

            result.extend(
                _parse_requirements(path)
            )

        elif name == "pyproject.toml":

            result.extend(
                _parse_pyproject(path)
            )

        elif name == "Cargo.toml":

            result.extend(
                _parse_cargo_toml(path)
            )

        elif name == "go.mod":

            result.extend(
                _parse_go_mod(path)
            )

        elif name == "pom.xml":

            result.extend(
                _parse_pom_xml(path)
            )

    # -------------------------------------------------------
    # De-duplicate dependencies.
    # -------------------------------------------------------

    unique: dict[
        tuple[str, str, str],
        Dependency,
    ] = {}

    for dependency in result:

        key = (
            dependency.ecosystem.lower(),
            dependency.name.lower(),
            dependency.version or "",
        )

        unique[key] = dependency

    return list(
        unique.values()
    )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def dependency_agent(
    state: AegisState,
) -> dict[str, Any]:

    local_path = state["local_path"]

    files = state.get(
        "files",
        [],
    )

    if not files:

        raise RuntimeError(
            "DependencyAgent requires ScannerAgent output."
        )

    dependencies = discover_dependencies(
        local_path,
        files,
    )

    audit_entry = (
        f"DependencyAgent: discovered "
        f"{len(dependencies)} direct dependencies"
    )

    return {
        "dependencies": dependencies,
        "audit_log": [audit_entry],
    }