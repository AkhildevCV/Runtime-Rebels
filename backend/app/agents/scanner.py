"""
AegisChain - Repository Scanner Agent

Responsibilities:
    - Identify repository metadata
    - Enumerate files
    - Classify files
    - Detect Git information
    - Produce the initial repository state

This agent should NOT:
    - Detect vulnerabilities
    - Generate patches
    - Modify repository files
    - Invent dependencies

The scanner is intentionally deterministic.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

try:
    from backend.app.state.models import (
        FileInfo,
        RepositoryInfo,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        FileInfo,
        RepositoryInfo,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

IGNORED_DIRECTORIES = {
    ".git",
    ".hg",
    ".svn",

    # Python
    ".venv",
    "venv",
    "__pycache__",

    # Node
    "node_modules",

    # Rust
    "target",

    # Java / Gradle
    ".gradle",

    # Build output
    "build",
    "dist",
    "out",

    # IDEs
    ".idea",
    ".vscode",

    # Caches
    ".cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",

    # Coverage
    ".coverage",
    "htmlcov",
}

MAX_FILE_SIZE = 5 * 1024 * 1024


# ---------------------------------------------------------------------------
# File classification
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

    ".c",
    ".h",
    ".cpp",
    ".hpp",
    ".cc",
    ".hh",

    ".rs",
    ".go",

    ".rb",
    ".php",

    ".swift",

    ".cs",

    ".scala",
    ".sh",
    ".bash",

    ".lua",
}

MANIFEST_FILES = {
    "package.json",
    "pyproject.toml",
    "setup.py",
    "setup.cfg",
    "requirements.txt",
    "requirements-dev.txt",

    "Pipfile",
    "Pipfile.lock",

    "Cargo.toml",

    "go.mod",

    "pom.xml",
    "build.gradle",
    "build.gradle.kts",

    "Gemfile",
    "composer.json",

    "Package.swift",

    "pubspec.yaml",

    "mix.exs",
}

LOCK_FILES = {
    "package-lock.json",
    "npm-shrinkwrap.json",
    "yarn.lock",
    "pnpm-lock.yaml",

    "poetry.lock",

    "Pipfile.lock",

    "Cargo.lock",

    "go.sum",

    "Gemfile.lock",

    "composer.lock",
}

CONFIG_EXTENSIONS = {
    ".toml",
    ".ini",
    ".cfg",
    ".conf",
    ".yaml",
    ".yml",
    ".json",
    ".xml",
}

DOCUMENTATION_NAMES = {
    "README",
    "README.md",
    "README.rst",
    "README.txt",

    "CHANGELOG.md",
    "CONTRIBUTING.md",
    "SECURITY.md",
    "LICENSE",
    "LICENSE.md",
}

TEST_DIRECTORIES = {
    "test",
    "tests",
    "__tests__",
    "spec",
}


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def _run_git(
    repository_path: Path,
    args: list[str],
) -> str | None:

    try:
        result = subprocess.run(
            ["git", "-C", str(repository_path), *args],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

        if result.returncode != 0:
            return None

        value = result.stdout.strip()

        return value or None

    except (
        subprocess.SubprocessError,
        OSError,
    ):
        return None


def _is_git_repository(path: Path) -> bool:

    return (
        (path / ".git").exists()
        or _run_git(path, ["rev-parse", "--git-dir"]) is not None
    )


def _get_git_branch(path: Path) -> str | None:

    return _run_git(
        path,
        ["branch", "--show-current"],
    )


def _get_git_commit(path: Path) -> str | None:

    return _run_git(
        path,
        ["rev-parse", "HEAD"],
    )


def _get_git_remote(path: Path) -> str | None:

    return _run_git(
        path,
        ["remote", "get-url", "origin"],
    )


# ---------------------------------------------------------------------------
# File classification
# ---------------------------------------------------------------------------

def _classify_file(
    path: Path,
    repository_root: Path,
) -> str:

    name = path.name
    suffix = path.suffix.lower()

    relative = path.relative_to(repository_root)

    parts = {part.lower() for part in relative.parts}

    # Tests take priority over source classification.
    if parts.intersection(TEST_DIRECTORIES):
        return "TEST"

    if name in DOCUMENTATION_NAMES:
        return "DOCUMENTATION"

    if name in LOCK_FILES:
        return "LOCKFILE"

    if name in MANIFEST_FILES:
        return "MANIFEST"

    if suffix in SOURCE_EXTENSIONS:
        return "SOURCE"

    if suffix in CONFIG_EXTENSIONS:
        return "CONFIG"

    if suffix in {
        ".md",
        ".rst",
        ".txt",
        ".adoc",
    }:
        return "DOCUMENTATION"

    return "UNKNOWN"


# ---------------------------------------------------------------------------
# File scanner
# ---------------------------------------------------------------------------

def _scan_files(
    repository_path: Path,
    warnings: list[str],
) -> list[FileInfo]:

    files: list[FileInfo] = []

    for root, directories, filenames in os.walk(repository_path):

        # Prevent traversal into ignored directories.
        directories[:] = [
            directory
            for directory in directories
            if directory not in IGNORED_DIRECTORIES
            and not directory.startswith(".git")
        ]

        root_path = Path(root)

        for filename in filenames:

            path = root_path / filename

            try:
                stat = path.stat()

            except OSError as exc:

                warnings.append(
                    f"Unable to inspect file {path}: {exc}"
                )

                continue

            relative_path = path.relative_to(
                repository_path
            )

            if stat.st_size > MAX_FILE_SIZE:

                warnings.append(
                    f"Skipped metadata processing for large file: "
                    f"{relative_path} ({stat.st_size} bytes)"
                )

            extension = path.suffix.lower()

            if not extension:
                extension = ""

            category = _classify_file(
                path,
                repository_path,
            )

            files.append(
                FileInfo(
                    path=str(relative_path),
                    extension=extension,
                    size_bytes=stat.st_size,
                    category=category,
                )
            )

    files.sort(
        key=lambda item: item.path
    )

    return files


# ---------------------------------------------------------------------------
# Repository scanner
# ---------------------------------------------------------------------------

def scan_repository(
    local_path: str,
) -> tuple[RepositoryInfo, list[FileInfo], list[str]]:

    repository_path = Path(
        local_path
    ).expanduser().resolve()

    warnings: list[str] = []

    if not repository_path.exists():

        raise FileNotFoundError(
            f"Repository does not exist: {repository_path}"
        )

    if not repository_path.is_dir():

        raise NotADirectoryError(
            f"Repository path is not a directory: "
            f"{repository_path}"
        )

    is_git = _is_git_repository(
        repository_path
    )

    branch = None
    commit_sha = None
    remote_url = None

    if is_git:

        branch = _get_git_branch(
            repository_path
        )

        commit_sha = _get_git_commit(
            repository_path
        )

        remote_url = _get_git_remote(
            repository_path
        )

    else:

        warnings.append(
            "Directory is not a Git repository."
        )

    repository = RepositoryInfo(
        url=remote_url,
        local_path=str(repository_path),
        name=repository_path.name,
        branch=branch,
        commit_sha=commit_sha,
        is_git_repository=is_git,
    )

    files = _scan_files(
        repository_path,
        warnings,
    )

    return (
        repository,
        files,
        warnings,
    )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def scanner_agent(
    state: AegisState,
) -> dict[str, Any]:

    local_path = state["local_path"]

    repository, files, warnings = scan_repository(
        local_path
    )

    audit_entry = (
        f"ScannerAgent: scanned repository "
        f"'{repository.name}' "
        f"({len(files)} files)"
    )

    return {
        "repository": repository,
        "files": files,
        "scanner_warnings": warnings,
        "audit_log": [audit_entry],
    }