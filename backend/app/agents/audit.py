"""
AegisChain - Security Audit Agent

Creates a human-readable audit record from the accumulated state.

The audit agent is deterministic.

It does not modify repository files.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

try:
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.state import AegisState


def _severity_count(
    vulnerabilities,
) -> dict[str, int]:

    result = {
        "CRITICAL": 0,
        "HIGH": 0,
        "MEDIUM": 0,
        "LOW": 0,
        "UNKNOWN": 0,
    }

    for vulnerability in vulnerabilities:

        severity = vulnerability.severity

        if severity in result:

            result[severity] += 1

    return result


def generate_audit_report(
    state: AegisState,
) -> str:

    repository = state.get(
        "repository"
    )

    vulnerabilities = state.get(
        "vulnerabilities",
        [],
    )

    dependencies = state.get(
        "dependencies",
        [],
    )

    reachability = state.get(
        "reachability",
        [],
    )

    risk = state.get(
        "risk_assessments",
        [],
    )

    patches = state.get(
        "patches",
        [],
    )

    tests = state.get(
        "test_results",
        [],
    )

    severity_counts = _severity_count(
        vulnerabilities
    )

    reachable = sum(
        1
        for result in reachability
        if result.status == "REACHABLE"
    )

    timestamp = datetime.now(
        timezone.utc
    ).isoformat()

    repository_name = (
        repository.name
        if repository
        else "unknown"
    )

    lines = [
        "=" * 72,
        "AEGISCHAIN SECURITY AUDIT",
        "=" * 72,
        f"Timestamp: {timestamp}",
        f"Repository: {repository_name}",
        "",
        "PIPELINE SUMMARY",
        "-" * 72,
        f"Dependencies: {len(dependencies)}",
        f"Vulnerabilities: {len(vulnerabilities)}",
        f"Reachable vulnerabilities: {reachable}",
        f"Patch proposals: {len(patches)}",
        f"Risk assessments: {len(risk)}",
        "",
        "VULNERABILITY SEVERITY",
        "-" * 72,
        f"Critical: {severity_counts['CRITICAL']}",
        f"High:     {severity_counts['HIGH']}",
        f"Medium:   {severity_counts['MEDIUM']}",
        f"Low:      {severity_counts['LOW']}",
        f"Unknown:  {severity_counts['UNKNOWN']}",
        "",
        "RISK ASSESSMENTS",
        "-" * 72,
    ]

    for assessment in risk:

        lines.append(
            (
                f"{assessment.vulnerability_id}: "
                f"{assessment.risk_score:.1f}/100 "
                f"({assessment.severity})"
            )
        )

        lines.append(
            f"  {assessment.reasoning}"
        )

        for evidence in assessment.evidence:

            lines.append(
                f"  Evidence: {evidence}"
            )

    lines.extend(
        [
            "",
            "TEST RESULTS",
            "-" * 72,
        ]
    )

    if not tests:

        lines.append(
            "No tests were executed."
        )

    for test in tests:

        lines.append(
            (
                f"{test.command}: "
                f"{'PASSED' if test.passed else 'FAILED'} "
                f"(exit={test.exit_code})"
            )
        )

    lines.extend(
        [
            "",
            "AUDIT EVENTS",
            "-" * 72,
        ]
    )

    for event in state.get(
        "audit_log",
        [],
    ):

        lines.append(
            f"- {event}"
        )

    lines.append(
        "=" * 72
    )

    return "\n".join(
        lines
    )


def audit_agent(
    state: AegisState,
) -> dict[str, Any]:

    report = generate_audit_report(
        state
    )

    return {
        "audit_log": [
            "AuditAgent: generated security audit report",
            report,
        ],
    }