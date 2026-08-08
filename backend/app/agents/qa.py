"""
AegisChain - QA Validation Agent

Responsibilities:
    - Create isolated working copy
    - Apply PatchDraft objects
    - Run project tests
    - Capture stdout/stderr
    - Produce TestResult
    - Never modify the original repository

Future:
    - Docker sandbox
    - network isolation
    - resource limits
    - mutation testing
    - security regression tests
"""

from __future__ import annotations

import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

try:
    from backend.app.state.models import (
        PatchDraft,
        TestResult,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        PatchDraft,
        TestResult,
    )
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Test command detection
# ---------------------------------------------------------------------------

def _contains_python_test_markers(
    root: Path,
) -> bool:

    if (
        (root / "pytest.ini").exists()
        or (root / "pyproject.toml").exists()
        or (root / "tox.ini").exists()
        or (root / "setup.cfg").exists()
    ):
        return True

    requirements_files = [
        root / "requirements.txt",
        root / "requirements-dev.txt",
        root / "requirements-dev.in",
        root / "requirements.in",
    ]

    for requirements_path in requirements_files:
        if requirements_path.exists():
            try:
                content = requirements_path.read_text(
                    encoding="utf-8",
                    errors="replace",
                )
            except OSError:
                content = ""

            if "pytest" in content.lower():
                return True

    return False


def _find_python_test_files(
    root: Path,
) -> bool:

    excluded_dirs = {
        ".git",
        ".hg",
        ".svn",
        ".venv",
        "venv",
        "node_modules",
        "__pycache__",
        "dist",
        "build",
        "target",
        ".mypy_cache",
        ".pytest_cache",
        "site-packages",
    }

    test_patterns = (
        "test_*.py",
        "*_test.py",
    )

    for pattern in test_patterns:
        for candidate in root.rglob(pattern):
            if not candidate.is_file():
                continue

            try:
                relative_parts = candidate.relative_to(root).parts
            except ValueError:
                relative_parts = ()

            if any(part in excluded_dirs for part in relative_parts):
                continue

            return True

    return False


def detect_test_command(
    local_path: str,
) -> str | None:

    root = Path(
        local_path
    )

    if (root / "package.json").exists():

        return "npm test -- --runInBand"

    if (
        root / "pytest.ini"
    ).exists() or (
        root / "pyproject.toml"
    ).exists() or (
        root / "tox.ini"
    ).exists() or (
        root / "setup.cfg"
    ).exists():

        return "pytest -q"

    if _contains_python_test_markers(root):
        return "pytest -q"

    if _find_python_test_files(root):
        return "pytest -q"

    if (root / "Cargo.toml").exists():

        return "cargo test"

    if (root / "go.mod").exists():

        return "go test ./..."

    if (root / "pom.xml").exists():

        return "mvn test"

    if (root / "build.gradle").exists():

        return "./gradlew test"

    return None


# ---------------------------------------------------------------------------
# Patch application
# ---------------------------------------------------------------------------

def apply_patch(
    root: Path,
    patch: PatchDraft,
) -> bool:

    if not patch.file_path:

        return False

    path = root / patch.file_path

    if not path.exists():

        return False

    try:

        content = path.read_text(
            encoding="utf-8",
            errors="replace",
        )

    except OSError:

        return False

    # -------------------------------------------------------
    # If snippets are not available, we cannot safely apply
    # the patch automatically.
    # -------------------------------------------------------

    if (
        patch.original_code_snippet is None
        or patch.patched_code_snippet is None
    ):

        return False

    original = patch.original_code_snippet
    replacement = patch.patched_code_snippet

    if original not in content:

        return False

    updated = content.replace(
        original,
        replacement,
        1,
    )

    try:

        path.write_text(
            updated,
            encoding="utf-8",
        )

    except OSError:

        return False

    return True


# ---------------------------------------------------------------------------
# Run tests
# ---------------------------------------------------------------------------

def run_tests(
    root: Path,
    command: str,
) -> TestResult:

    start = time.monotonic()

    try:

        result = subprocess.run(
            command,
            cwd=root,
            shell=True,
            capture_output=True,
            text=True,
            timeout=600,
            check=False,
        )

        duration = (
            time.monotonic()
            - start
        )

        return TestResult(
            passed=result.returncode == 0,
            command=command,
            exit_code=result.returncode,
            stdout=result.stdout[-50000:],
            stderr=result.stderr[-50000:],
            duration_seconds=duration,
        )

    except subprocess.TimeoutExpired as exc:

        duration = (
            time.monotonic()
            - start
        )

        return TestResult(
            passed=False,
            command=command,
            exit_code=-1,
            stdout=(
                exc.stdout or ""
            )[-50000:]
            if isinstance(
                exc.stdout,
                str,
            )
            else "",
            stderr=(
                exc.stderr or ""
            )[-50000:]
            if isinstance(
                exc.stderr,
                str,
            )
            else "",
            duration_seconds=duration,
        )

    except OSError as exc:

        duration = (
            time.monotonic()
            - start
        )

        return TestResult(
            passed=False,
            command=command,
            exit_code=-1,
            stdout="",
            stderr=str(exc),
            duration_seconds=duration,
        )


# ---------------------------------------------------------------------------
# LangGraph node
# ---------------------------------------------------------------------------

def qa_agent(
    state: AegisState,
) -> dict[str, Any]:

    local_path = state["local_path"]

    patches = state.get(
        "patches",
        [],
    )

    command = detect_test_command(
        local_path
    )

    if command is None:

        result = TestResult(
            passed=False,
            command="",
            exit_code=-1,
            stderr=(
                "No supported test framework "
                "was detected."
            ),
        )

        return {
            "test_results": [result],
            "tests_passed": False,
            "retry_count": state.get(
                "retry_count",
                0,
            ) + 1,
            "audit_log": [
                "QAAgent: no test framework detected"
            ],
        }

    # -------------------------------------------------------
    # Temporary isolated working directory.
    # -------------------------------------------------------

    temporary_directory = tempfile.mkdtemp(
        prefix="aegischain-qa-"
    )

    temporary_root = Path(
        temporary_directory
    ) / Path(local_path).name

    try:

        shutil.copytree(
            local_path,
            temporary_root,
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns(
                ".git",
                "node_modules",
                ".venv",
                "venv",
                "__pycache__",
                "target",
            ),
        )

        patch_failures = 0

        for patch in patches:

            if not apply_patch(
                temporary_root,
                patch,
            ):

                patch_failures += 1

        if patch_failures:

            result = TestResult(
                passed=False,
                command=command,
                exit_code=-2,
                stderr=(
                    f"{patch_failures} patch(es) "
                    "could not be safely applied."
                ),
            )

            return {
                "test_results": [result],
                "tests_passed": False,
                "retry_count": state.get(
                    "retry_count",
                    0,
                ) + 1,
                "audit_log": [
                    (
                        "QAAgent: patch application "
                        "failed; tests not executed"
                    )
                ],
            }

        result = run_tests(
            temporary_root,
            command,
        )

        return {
            "test_results": [result],
            "tests_passed": result.passed,
            "retry_count": (
                state.get(
                    "retry_count",
                    0,
                ) + 1
                if not result.passed
                else state.get(
                    "retry_count",
                    0,
                )
            ),
            "audit_log": [
                (
                    "QAAgent: tests "
                    f"{'PASSED' if result.passed else 'FAILED'}"
                )
            ],
        }

    finally:

        shutil.rmtree(
            temporary_directory,
            ignore_errors=True,
        )