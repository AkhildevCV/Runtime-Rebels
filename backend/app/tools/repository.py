from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Optional

try:
    from backend.app.state.models import (
        FileInfo,
        RepositoryInfo,
    )
except ModuleNotFoundError:
    from app.state.models import (
        FileInfo,
        RepositoryInfo,
    )


class RepositoryScanner:
    """
    Scans a local repository without executing repository code.
    """

    DEFAULT_IGNORED_DIRECTORIES = {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".tox",
        "dist",
        "build",
        "target",
        ".next",
        ".nuxt",
        ".turbo",
        "coverage",
        ".idea",
        ".vscode",
    }

    SOURCE_EXTENSIONS = {
        ".py",
        ".js",
        ".jsx",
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
        ".cc",
        ".cxx",
        ".hpp",
        ".cs",
        ".rb",
        ".php",
        ".swift",
        ".scala",
        ".sh",
        ".bash",
        ".zsh",
        ".lua",
        ".dart",
        ".ex",
        ".exs",
        ".erl",
        ".hrl",
    }

    MANIFEST_FILES = {
        "package.json",
        "pyproject.toml",
        "setup.py",
        "setup.cfg",
        "requirements.txt",
        "Pipfile",
        "Pipfile.lock",
        "poetry.lock",
        "uv.lock",
        "Cargo.toml",
        "Cargo.lock",
        "go.mod",
        "go.sum",
        "pom.xml",
        "build.gradle",
        "build.gradle.kts",
        "composer.json",
        "Gemfile",
        "Gemfile.lock",
        "Package.swift",
        "pubspec.yaml",
        "mix.exs",
    }

    LOCKFILES = {
        "package-lock.json",
        "npm-shrinkwrap.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "Pipfile.lock",
        "poetry.lock",
        "uv.lock",
        "Cargo.lock",
        "go.sum",
        "composer.lock",
        "Gemfile.lock",
    }

    CONFIG_FILES = {
        ".env",
        ".env.example",
        ".env.template",
        "dockerfile",
        "Dockerfile",
        "docker-compose.yml",
        "docker-compose.yaml",
        "Makefile",
        "CMakeLists.txt",
        "vite.config.js",
        "vite.config.ts",
        "next.config.js",
        "next.config.mjs",
        "tsconfig.json",
        "eslint.config.js",
        ".eslintrc",
        ".eslintrc.json",
        "pytest.ini",
        "tox.ini",
        ".flake8",
        "ruff.toml",
    }

    DOCUMENTATION_FILES = {
        "README",
        "LICENSE",
        "CHANGELOG",
        "CONTRIBUTING",
        "SECURITY",
    }

    def __init__(
        self,
        ignored_directories: Optional[set[str]] = None,
        max_file_size: int = 10 * 1024 * 1024,
    ):
        self.ignored_directories = (
            ignored_directories
            if ignored_directories is not None
            else self.DEFAULT_IGNORED_DIRECTORIES
        )

        self.max_file_size = max_file_size

    # --------------------------------------------------------
    # Public API
    # --------------------------------------------------------

    def scan(
        self,
        local_path: str,
    ) -> tuple[RepositoryInfo, list[FileInfo], list[str]]:
        """
        Scan a repository.

        Returns:
            repository information
            discovered files
            warnings
        """

        root = Path(local_path).expanduser().resolve()

        if not root.exists():
            raise FileNotFoundError(
                f"Repository path does not exist: {root}"
            )

        if not root.is_dir():
            raise NotADirectoryError(
                f"Repository path is not a directory: {root}"
            )

        warnings: list[str] = []

        is_git = self._is_git_repository(root)

        repository = RepositoryInfo(
            url=self._get_remote_url(root) if is_git else None,
            local_path=str(root),
            name=root.name,
            branch=self._get_branch(root) if is_git else None,
            commit_sha=self._get_commit(root) if is_git else None,
            is_git_repository=is_git,
        )

        files: list[FileInfo] = []

        for current_root, directories, filenames in os.walk(root):

            directories[:] = [
                directory
                for directory in directories
                if directory not in self.ignored_directories
            ]

            for filename in filenames:
                path = Path(current_root) / filename

                try:
                    relative = path.relative_to(root)
                except ValueError:
                    continue

                try:
                    stat = path.stat()
                except OSError as exc:
                    warnings.append(
                        f"Could not stat {relative}: {exc}"
                    )
                    continue

                if stat.st_size > self.max_file_size:
                    warnings.append(
                        f"Skipped large file: {relative}"
                    )
                    continue

                extension = path.suffix.lower()

                category = self._classify_file(
                    path=path,
                    extension=extension,
                )

                files.append(
                    FileInfo(
                        path=str(relative),
                        extension=extension,
                        size_bytes=stat.st_size,
                        category=category,
                    )
                )

        files.sort(key=lambda item: item.path)

        return repository, files, warnings

    # --------------------------------------------------------
    # Classification
    # --------------------------------------------------------

    def _classify_file(
        self,
        path: Path,
        extension: str,
    ) -> str:

        name = path.name

        if name in self.MANIFEST_FILES:
            return "MANIFEST"

        if name in self.LOCKFILES:
            return "LOCKFILE"

        if name in self.CONFIG_FILES:
            return "CONFIG"

        upper_name = name.upper()

        for documentation_name in self.DOCUMENTATION_FILES:
            if upper_name.startswith(documentation_name):
                return "DOCUMENTATION"

        lower_path = str(path).lower()

        if (
            "/test/" in lower_path
            or "/tests/" in lower_path
            or name.startswith("test_")
            or name.endswith("_test.py")
            or ".test." in name
            or ".spec." in name
        ):
            return "TEST"

        if extension in self.SOURCE_EXTENSIONS:
            return "SOURCE"

        return "UNKNOWN"

    # --------------------------------------------------------
    # Git
    # --------------------------------------------------------

    def _run_git(
        self,
        root: Path,
        args: list[str],
    ) -> Optional[str]:

        try:
            result = subprocess.run(
                ["git", *args],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except (
            FileNotFoundError,
            subprocess.TimeoutExpired,
        ):
            return None

        if result.returncode != 0:
            return None

        value = result.stdout.strip()

        return value or None

    def _is_git_repository(
        self,
        root: Path,
    ) -> bool:

        result = self._run_git(
            root,
            ["rev-parse", "--is-inside-work-tree"],
        )

        return result == "true"

    def _get_branch(
        self,
        root: Path,
    ) -> Optional[str]:

        return self._run_git(
            root,
            ["branch", "--show-current"],
        )

    def _get_commit(
        self,
        root: Path,
    ) -> Optional[str]:

        return self._run_git(
            root,
            ["rev-parse", "HEAD"],
        )

    def _get_remote_url(
        self,
        root: Path,
    ) -> Optional[str]:

        return self._run_git(
            root,
            ["remote", "get-url", "origin"],
        )

    # --------------------------------------------------------
    # Convenience
    # --------------------------------------------------------

    def build_summary(
        self,
        repository: RepositoryInfo,
        files: list[FileInfo],
    ) -> str:
        """
        Build compact metadata for Gemini/project analysis.
        """

        extension_counts: dict[str, int] = {}

        for file in files:
            extension_counts[file.extension] = (
                extension_counts.get(file.extension, 0) + 1
            )

        lines = [
            f"Repository: {repository.name}",
            f"Path: {repository.local_path}",
            f"Git repository: {repository.is_git_repository}",
            f"Branch: {repository.branch}",
            f"Commit: {repository.commit_sha}",
            "",
            f"Total files: {len(files)}",
            "",
            "File extensions:",
        ]

        for extension, count in sorted(
            extension_counts.items(),
            key=lambda item: item[1],
            reverse=True,
        ):
            lines.append(
                f"- {extension or '[no extension]'}: {count}"
            )

        lines.append("")
        lines.append("Files:")

        for file in files[:500]:
            lines.append(
                f"- {file.path} "
                f"[{file.category}] "
                f"{file.size_bytes} bytes"
            )

        return "\n".join(lines)