"""
AegisChain - Release / Pull Request Agent

Responsibilities:
    - Verify QA
    - Verify human approval
    - Create a Git branch
    - Apply approved patches
    - Commit changes
    - Push branch
    - Optionally create GitHub pull request

Safety rules:
    - Never release if tests failed
    - Never release without explicit approval
    - Never modify the original repository before approval
    - Never force push
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path
from typing import Any

import requests

try:
    from backend.app.state.models import PatchDraft
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import PatchDraft
    from app.state.state import AegisState


# ---------------------------------------------------------------------------
# Git helpers
# ---------------------------------------------------------------------------

def _run_git(
    root: Path,
    args: list[str],
) -> tuple[bool, str]:

    try:

        result = subprocess.run(
            ["git", *args],
            cwd=root,
            capture_output=True,
            text=True,
            check=False,
        )

        output = (
            result.stdout.strip()
            or result.stderr.strip()
        )

        return (
            result.returncode == 0,
            output,
        )

    except OSError as exc:

        return (
            False,
            str(exc),
        )


# ---------------------------------------------------------------------------
# Patch application
# ---------------------------------------------------------------------------

def apply_patch(
    root: Path,
    patch: PatchDraft,
) -> bool:

    if not patch.file_path:
        return False

    if (
        patch.original_code_snippet is None
        or patch.patched_code_snippet is None
    ):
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

    if (
        patch.original_code_snippet
        not in content
    ):

        return False

    updated = content.replace(
        patch.original_code_snippet,
        patch.patched_code_snippet,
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
# GitHub PR
# ---------------------------------------------------------------------------

def create_github_pr(
    repository_url: str,
    branch: str,
    title: str,
    body: str,
) -> str | None:

    token = os.getenv(
        "GITHUB_TOKEN"
    )

    if not token:
        return None

    # -------------------------------------------------------
    # Expected:
    # https://github.com/owner/repository.git
    # -------------------------------------------------------

    cleaned = repository_url.rstrip(
        "/"
    )

    if cleaned.endswith(
        ".git"
    ):

        cleaned = cleaned[:-4]

    if "github.com/" not in cleaned:

        return None

    owner_repo = cleaned.split(
        "github.com/",
        1,
    )[1]

    if "/" not in owner_repo:

        return None

    owner, repo = owner_repo.split(
        "/",
        1,
    )

    api_url = (
        f"https://api.github.com/repos/"
        f"{owner}/{repo}/pulls"
    )

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    payload = {
        "title": title,
        "body": body,
        "head": branch,
        "base": "main",
    }

    try:

        response = requests.post(
            api_url,
            headers=headers,
            json=payload,
            timeout=20,
        )

        if response.status_code not in {
            200,
            201,
        }:

            return None

        data = response.json()

        url = data.get(
            "html_url"
        )

        return (
            str(url)
            if url
            else None
        )

    except (
        requests.RequestException,
        ValueError,
    ):

        return None


# ---------------------------------------------------------------------------
# Release agent
# ---------------------------------------------------------------------------

def release_agent(
    state: AegisState,
) -> dict[str, Any]:

    local_path = state["local_path"]

    root = Path(
        local_path
    ).resolve()

    tests_passed = state.get(
        "tests_passed",
        False,
    )

    approved = state.get(
        "approved"
    )

    approval_required = state.get(
        "approval_required",
        True,
    )

    patches = state.get(
        "patches",
        [],
    )

    # -------------------------------------------------------
    # Hard safety gates.
    # -------------------------------------------------------

    if not tests_passed:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: STOPPED - "
                    "QA tests did not pass"
                )
            ],
        }

    if approval_required and approved is not True:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: STOPPED - "
                    "human approval required"
                )
            ],
        }

    if not patches:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: no patches available; "
                    "nothing to release"
                )
            ],
        }

    # -------------------------------------------------------
    # Verify Git.
    # -------------------------------------------------------

    success, output = _run_git(
        root,
        ["rev-parse", "--is-inside-work-tree"],
    )

    if not success:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: repository is not "
                    "a Git working tree"
                ),
                output,
            ],
        }

    # -------------------------------------------------------
    # Get current branch.
    # -------------------------------------------------------

    _, current_branch = _run_git(
        root,
        ["branch", "--show-current"],
    )

    if not current_branch:

        current_branch = "main"

    # -------------------------------------------------------
    # Create unique branch.
    # -------------------------------------------------------

    pipeline_id = state[
        "pipeline_id"
    ]

    branch_name = (
        f"aegischain/security-fix/"
        f"{pipeline_id[:12]}"
    )

    success, output = _run_git(
        root,
        [
            "switch",
            "-c",
            branch_name,
        ],
    )

    if not success:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: failed to create "
                    f"branch {branch_name}"
                ),
                output,
            ],
        }

    # -------------------------------------------------------
    # Apply patches.
    # -------------------------------------------------------

    applied = 0

    for patch in patches:

        if apply_patch(
            root,
            patch,
        ):

            applied += 1

    if applied != len(patches):

        return {
            "audit_log": [
                (
                    "ReleaseAgent: STOPPED - only "
                    f"{applied}/{len(patches)} patches "
                    "could be applied"
                )
            ],
        }

    # -------------------------------------------------------
    # Git status.
    # -------------------------------------------------------

    success, status = _run_git(
        root,
        [
            "status",
            "--short",
        ],
    )

    if not success:

        return {
            "audit_log": [
                "ReleaseAgent: unable to inspect Git status",
                status,
            ],
        }

    if not status:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: no repository changes "
                    "were produced"
                )
            ],
        }

    # -------------------------------------------------------
    # Stage.
    # -------------------------------------------------------

    success, output = _run_git(
        root,
        [
            "add",
            "-A",
        ],
    )

    if not success:

        return {
            "audit_log": [
                "ReleaseAgent: git add failed",
                output,
            ],
        }

    # -------------------------------------------------------
    # Commit.
    # -------------------------------------------------------

    commit_message = (
        "fix(security): remediate vulnerable dependencies"
    )

    success, output = _run_git(
        root,
        [
            "commit",
            "-m",
            commit_message,
        ],
    )

    if not success:

        return {
            "audit_log": [
                "ReleaseAgent: git commit failed",
                output,
            ],
        }

    # -------------------------------------------------------
    # Push.
    # -------------------------------------------------------

    success, output = _run_git(
        root,
        [
            "push",
            "--set-upstream",
            "origin",
            branch_name,
        ],
    )

    if not success:

        return {
            "audit_log": [
                (
                    "ReleaseAgent: commit created but "
                    "push failed"
                ),
                output,
            ],
        }

    # -------------------------------------------------------
    # Create PR.
    # -------------------------------------------------------

    repository = state.get(
        "repository"
    )

    pr_url = None

    if repository and repository.url:

        pr_url = create_github_pr(
            repository_url=repository.url,
            branch=branch_name,
            title=(
                "AegisChain security remediation"
            ),
            body=(
                "Automated security remediation "
                "generated by AegisChain.\n\n"
                "QA validation passed before release."
            ),
        )

    return {
        "pr_url": pr_url,
        "audit_log": [
            (
                "ReleaseAgent: successfully created "
                f"branch {branch_name}"
            ),
            (
                "ReleaseAgent: applied "
                f"{applied} patches"
            ),
            (
                "ReleaseAgent: pushed branch "
                f"{branch_name}"
            ),
            (
                f"ReleaseAgent: PR = {pr_url}"
                if pr_url
                else (
                    "ReleaseAgent: PR was not created"
                )
            ),
        ],
    }