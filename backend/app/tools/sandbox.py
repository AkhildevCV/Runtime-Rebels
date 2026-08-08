from __future__ import annotations

import os
import shlex
import subprocess
import time
from dataclasses import dataclass
from typing import Optional


@dataclass
class CommandResult:
    passed: bool

    command: str

    exit_code: int

    stdout: str = ""

    stderr: str = ""

    duration_seconds: float = 0.0


class SandboxRunner:
    """
    Controlled command execution for AegisChain.

    Default behavior is intentionally restrictive.

    For truly untrusted repositories, Docker mode should be used
    instead of executing commands directly on the host.
    """

    SAFE_COMMANDS = {
        "pytest",
        "python",
        "python3",
        "npm",
        "pnpm",
        "yarn",
        "cargo",
        "go",
        "mvn",
        "gradle",
        "dotnet",
        "make",
    }

    def __init__(
        self,
        timeout: int = 300,
        docker_enabled: bool = False,
    ):
        self.timeout = timeout

        self.docker_enabled = docker_enabled

    # ========================================================
    # Public API
    # ========================================================

    def run(
        self,
        command: str,
        cwd: str,
    ) -> CommandResult:

        self._validate_command(
            command
        )

        if self.docker_enabled:

            return self._run_docker(
                command,
                cwd,
            )

        return self._run_local(
            command,
            cwd,
        )

    # ========================================================
    # Validation
    # ========================================================

    def _validate_command(
        self,
        command: str,
    ) -> None:

        parts = shlex.split(
            command
        )

        if not parts:
            raise ValueError(
                "Empty command"
            )

        executable = os.path.basename(
            parts[0]
        )

        if executable not in self.SAFE_COMMANDS:
            raise PermissionError(
                f"Command not allowed: {executable}"
            )

        dangerous_tokens = {
            "rm",
            "sudo",
            "chmod",
            "chown",
            "mount",
            "umount",
            "mkfs",
            "shutdown",
            "reboot",
        }

        for part in parts:

            if part in dangerous_tokens:

                raise PermissionError(
                    f"Dangerous command token: {part}"
                )

    # ========================================================
    # Local
    # ========================================================

    def _run_local(
        self,
        command: str,
        cwd: str,
    ) -> CommandResult:

        environment = self._safe_environment()

        start = time.monotonic()

        try:

            process = subprocess.run(
                shlex.split(command),
                cwd=cwd,
                env=environment,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )

            duration = (
                time.monotonic()
                - start
            )

            return CommandResult(
                passed=(
                    process.returncode == 0
                ),
                command=command,
                exit_code=process.returncode,
                stdout=process.stdout,
                stderr=process.stderr,
                duration_seconds=duration,
            )

        except subprocess.TimeoutExpired as exc:

            duration = (
                time.monotonic()
                - start
            )

            return CommandResult(
                passed=False,
                command=command,
                exit_code=-1,
                stdout=(
                    exc.stdout
                    or ""
                    if isinstance(
                        exc.stdout,
                        str,
                    )
                    else ""
                ),
                stderr=(
                    "Command timed out."
                ),
                duration_seconds=duration,
            )

    # ========================================================
    # Docker
    # ========================================================

    def _run_docker(
        self,
        command: str,
        cwd: str,
    ) -> CommandResult:

        absolute_cwd = os.path.abspath(
            cwd
        )

        docker_command = [
            "docker",
            "run",
            "--rm",

            "--network",
            "none",

            "--cpus",
            "2",

            "--memory",
            "2g",

            "--pids-limit",
            "256",

            "--read-only",

            "--tmpfs",
            "/tmp:rw,noexec,nosuid,size=256m",

            "-v",
            f"{absolute_cwd}:/workspace:rw",

            "-w",
            "/workspace",

            "python:3.12-slim",

            "sh",
            "-c",
            command,
        ]

        start = time.monotonic()

        try:

            process = subprocess.run(
                docker_command,
                capture_output=True,
                text=True,
                timeout=self.timeout,
                check=False,
            )

            duration = (
                time.monotonic()
                - start
            )

            return CommandResult(
                passed=(
                    process.returncode == 0
                ),
                command=command,
                exit_code=process.returncode,
                stdout=process.stdout,
                stderr=process.stderr,
                duration_seconds=duration,
            )

        except subprocess.TimeoutExpired:

            duration = (
                time.monotonic()
                - start
            )

            return CommandResult(
                passed=False,
                command=command,
                exit_code=-1,
                stderr="Docker command timed out.",
                duration_seconds=duration,
            )

    # ========================================================
    # Environment
    # ========================================================

    def _safe_environment(
        self,
    ) -> dict[str, str]:

        allowed = {
            "PATH",
            "HOME",
            "LANG",
            "LC_ALL",
            "TMPDIR",
        }

        environment = {
            key: value
            for key, value in os.environ.items()
            if key in allowed
        }

        return environment