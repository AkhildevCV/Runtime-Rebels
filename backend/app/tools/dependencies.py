from __future__ import annotations

import json
import re
import tomllib
from pathlib import Path
from typing import Optional

try:
    from backend.app.state.models import (
        Dependency,
        DependencyEdge,
        DependencyGraph,
        DependencyNode,
    )
except ModuleNotFoundError:
    from app.state.models import (
        Dependency,
        DependencyEdge,
        DependencyGraph,
        DependencyNode,
    )


class DependencyAnalyzer:
    """
    Discover dependencies from package manifests.

    This tool does not install packages and does not execute
    arbitrary project code.
    """

    def analyze(
        self,
        repository_path: str,
    ) -> tuple[list[Dependency], DependencyGraph, list[str]]:

        root = Path(repository_path).expanduser().resolve()

        dependencies: list[Dependency] = []
        warnings: list[str] = []

        dependencies.extend(
            self._parse_pyproject(root, warnings)
        )

        dependencies.extend(
            self._parse_requirements(root, warnings)
        )

        dependencies.extend(
            self._parse_package_json(root, warnings)
        )

        dependencies.extend(
            self._parse_cargo(root, warnings)
        )

        dependencies.extend(
            self._parse_go_mod(root, warnings)
        )

        dependencies.extend(
            self._parse_pom(root, warnings)
        )

        dependencies = self._deduplicate(dependencies)

        graph = self._build_graph(dependencies)

        return dependencies, graph, warnings

    # ========================================================
    # Python
    # ========================================================

    def _parse_pyproject(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        path = root / "pyproject.toml"

        if not path.exists():
            return []

        result: list[Dependency] = []

        try:
            with path.open("rb") as file:
                data = tomllib.load(file)
        except Exception as exc:
            warnings.append(
                f"Could not parse pyproject.toml: {exc}"
            )
            return []

        project = data.get("project", {})

        for raw in project.get("dependencies", []):
            name, version = self._split_python_requirement(
                raw
            )

            if not name:
                continue

            result.append(
                Dependency(
                    name=name,
                    version=version,
                    ecosystem="PyPI",
                    direct=True,
                    dependency_type="RUNTIME",
                    source_file="pyproject.toml",
                    purl=f"pkg:pypi/{name}"
                    + (
                        f"@{version}"
                        if version
                        else ""
                    ),
                )
            )

        optional = project.get(
            "optional-dependencies",
            {},
        )

        for group, values in optional.items():
            for raw in values:

                name, version = (
                    self._split_python_requirement(raw)
                )

                if not name:
                    continue

                result.append(
                    Dependency(
                        name=name,
                        version=version,
                        ecosystem="PyPI",
                        direct=True,
                        dependency_type="OPTIONAL",
                        source_file="pyproject.toml",
                        purl=f"pkg:pypi/{name}"
                        + (
                            f"@{version}"
                            if version
                            else ""
                        ),
                    )
                )

        return result

    def _parse_requirements(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        candidates = [
            root / "requirements.txt",
            root / "requirements-dev.txt",
        ]

        result: list[Dependency] = []

        for path in candidates:

            if not path.exists():
                continue

            try:
                lines = path.read_text(
                    encoding="utf-8"
                ).splitlines()
            except UnicodeDecodeError as exc:
                warnings.append(
                    f"Could not decode {path.name}: {exc}"
                )
                continue

            for line in lines:

                line = line.strip()

                if (
                    not line
                    or line.startswith("#")
                    or line.startswith("-")
                ):
                    continue

                name, version = (
                    self._split_python_requirement(line)
                )

                if not name:
                    continue

                dependency_type = (
                    "DEVELOPMENT"
                    if "dev" in path.name.lower()
                    else "RUNTIME"
                )

                result.append(
                    Dependency(
                        name=name,
                        version=version,
                        ecosystem="PyPI",
                        direct=True,
                        dependency_type=dependency_type,
                        source_file=path.name,
                        purl=f"pkg:pypi/{name}"
                        + (
                            f"@{version}"
                            if version
                            else ""
                        ),
                    )
                )

        return result

    def _split_python_requirement(
        self,
        requirement: str,
    ) -> tuple[str, Optional[str]]:

        requirement = requirement.strip()

        requirement = requirement.split(";")[0].strip()

        match = re.match(
            r"^([A-Za-z0-9_.-]+)\s*(.*)$",
            requirement,
        )

        if not match:
            return "", None

        name = match.group(1)

        specifier = match.group(2).strip()

        version = None

        match_version = re.search(
            r"(?:==|~=|>=|<=|>|<)\s*([0-9][^,\s]*)",
            specifier,
        )

        if match_version:
            version = match_version.group(1)

        return name, version

    # ========================================================
    # npm
    # ========================================================

    def _parse_package_json(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        path = root / "package.json"

        if not path.exists():
            return []

        try:
            data = json.loads(
                path.read_text(encoding="utf-8")
            )
        except Exception as exc:
            warnings.append(
                f"Could not parse package.json: {exc}"
            )
            return []

        result: list[Dependency] = []

        for name, version in data.get(
            "dependencies",
            {},
        ).items():

            result.append(
                Dependency(
                    name=name,
                    version=self._clean_npm_version(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="RUNTIME",
                    source_file="package.json",
                    purl=f"pkg:npm/{name}",
                )
            )

        for name, version in data.get(
            "devDependencies",
            {},
        ).items():

            result.append(
                Dependency(
                    name=name,
                    version=self._clean_npm_version(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="DEVELOPMENT",
                    source_file="package.json",
                    purl=f"pkg:npm/{name}",
                )
            )

        for name, version in data.get(
            "optionalDependencies",
            {},
        ).items():

            result.append(
                Dependency(
                    name=name,
                    version=self._clean_npm_version(version),
                    ecosystem="npm",
                    direct=True,
                    dependency_type="OPTIONAL",
                    source_file="package.json",
                    purl=f"pkg:npm/{name}",
                )
            )

        return result

    def _clean_npm_version(
        self,
        version: str,
    ) -> Optional[str]:

        if not version:
            return None

        if version.startswith("workspace:"):
            return None

        if version.startswith("file:"):
            return None

        match = re.search(
            r"\d+(?:\.\d+)+(?:[-+][A-Za-z0-9.-]+)?",
            version,
        )

        if match:
            return match.group(0)

        return None

    # ========================================================
    # Rust
    # ========================================================

    def _parse_cargo(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        path = root / "Cargo.toml"

        if not path.exists():
            return []

        try:
            with path.open("rb") as file:
                data = tomllib.load(file)
        except Exception as exc:
            warnings.append(
                f"Could not parse Cargo.toml: {exc}"
            )
            return []

        result: list[Dependency] = []

        for section, dependency_type in [
            ("dependencies", "RUNTIME"),
            ("dev-dependencies", "DEVELOPMENT"),
            ("build-dependencies", "DEVELOPMENT"),
        ]:

            values = data.get(section, {})

            for name, value in values.items():

                version = None

                if isinstance(value, str):
                    version = value

                elif isinstance(value, dict):
                    version = value.get("version")

                result.append(
                    Dependency(
                        name=name,
                        version=version,
                        ecosystem="crates.io",
                        direct=True,
                        dependency_type=dependency_type,
                        source_file="Cargo.toml",
                        purl=f"pkg:cargo/{name}"
                        + (
                            f"@{version}"
                            if version
                            else ""
                        ),
                    )
                )

        return result

    # ========================================================
    # Go
    # ========================================================

    def _parse_go_mod(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        path = root / "go.mod"

        if not path.exists():
            return []

        result: list[Dependency] = []

        try:
            lines = path.read_text(
                encoding="utf-8"
            ).splitlines()
        except Exception as exc:
            warnings.append(
                f"Could not read go.mod: {exc}"
            )
            return []

        inside_require = False

        for line in lines:

            stripped = line.strip()

            if stripped.startswith("require ("):
                inside_require = True
                continue

            if inside_require and stripped == ")":
                inside_require = False
                continue

            if inside_require:
                parts = stripped.split()

                if len(parts) >= 2:
                    name = parts[0]
                    version = parts[1]

                    result.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem="Go",
                            direct=True,
                            dependency_type="RUNTIME",
                            source_file="go.mod",
                            purl=f"pkg:golang/{name}@{version}",
                        )
                    )

                continue

            if stripped.startswith("require "):

                parts = stripped.split()

                if len(parts) >= 3:
                    name = parts[1]
                    version = parts[2]

                    result.append(
                        Dependency(
                            name=name,
                            version=version,
                            ecosystem="Go",
                            direct=True,
                            dependency_type="RUNTIME",
                            source_file="go.mod",
                            purl=f"pkg:golang/{name}@{version}",
                        )
                    )

        return result

    # ========================================================
    # Maven
    # ========================================================

    def _parse_pom(
        self,
        root: Path,
        warnings: list[str],
    ) -> list[Dependency]:

        path = root / "pom.xml"

        if not path.exists():
            return []

        try:
            import xml.etree.ElementTree as ET

            tree = ET.parse(path)
            root_xml = tree.getroot()

        except Exception as exc:
            warnings.append(
                f"Could not parse pom.xml: {exc}"
            )
            return []

        result: list[Dependency] = []

        namespace = ""

        if root_xml.tag.startswith("{"):
            namespace = root_xml.tag.split("}")[0] + "}"

        dependencies = root_xml.find(
            f"{namespace}dependencies"
        )

        if dependencies is None:
            return result

        for dependency in dependencies.findall(
            f"{namespace}dependency"
        ):

            group_id = dependency.find(
                f"{namespace}groupId"
            )

            artifact_id = dependency.find(
                f"{namespace}artifactId"
            )

            version = dependency.find(
                f"{namespace}version"
            )

            scope = dependency.find(
                f"{namespace}scope"
            )

            if (
                group_id is None
                or artifact_id is None
            ):
                continue

            name = (
                f"{group_id.text}:"
                f"{artifact_id.text}"
            )

            dep_version = (
                version.text
                if version is not None
                else None
            )

            dep_type = "RUNTIME"

            if scope is not None and scope.text in {
                "test",
                "provided",
            }:
                dep_type = "DEVELOPMENT"

            result.append(
                Dependency(
                    name=name,
                    version=dep_version,
                    ecosystem="Maven",
                    direct=True,
                    dependency_type=dep_type,
                    source_file="pom.xml",
                    purl=(
                        f"pkg:maven/"
                        f"{group_id.text}/"
                        f"{artifact_id.text}"
                        + (
                            f"@{dep_version}"
                            if dep_version
                            else ""
                        )
                    ),
                )
            )

        return result

    # ========================================================
    # Graph
    # ========================================================

    def _build_graph(
        self,
        dependencies: list[Dependency],
    ) -> DependencyGraph:

        nodes: list[DependencyNode] = []

        edges: list[DependencyEdge] = []

        for dependency in dependencies:

            nodes.append(
                DependencyNode(
                    name=dependency.name,
                    version=dependency.version,
                    ecosystem=dependency.ecosystem,
                    direct=dependency.direct,
                    dependencies=[],
                )
            )

        return DependencyGraph(
            nodes=nodes,
            edges=edges,
        )

    # ========================================================
    # Deduplication
    # ========================================================

    def _deduplicate(
        self,
        dependencies: list[Dependency],
    ) -> list[Dependency]:

        seen: set[tuple[str, str, Optional[str]]] = set()

        result: list[Dependency] = []

        for dependency in dependencies:

            key = (
                dependency.ecosystem,
                dependency.name.lower(),
                dependency.version,
            )

            if key in seen:
                continue

            seen.add(key)
            result.append(dependency)

        return result