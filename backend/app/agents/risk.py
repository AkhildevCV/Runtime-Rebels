"""
AegisChain - Security Risk Assessment Agent

Converts vulnerability intelligence + reachability information
into an actionable 0-100 risk score.

This is initially deterministic and explainable.

Later:
    - EPSS
    - CISA KEV
    - exploit maturity
    - asset criticality
    - business impact
    - attack path analysis
"""

from __future__ import annotations

from typing import Any

try:
    from backend.app.state.models import (
        ReachabilityResult,
        RiskAssessment,
        Vulnerability,
    )
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.models import (
        ReachabilityResult,
        RiskAssessment,
        Vulnerability,
    )
    from app.state.state import AegisState


SEVERITY_BASE = {
    "CRITICAL": 90.0,
    "HIGH": 75.0,
    "MEDIUM": 50.0,
    "LOW": 25.0,
    "UNKNOWN": 10.0,
}


def _find_reachability(
    vulnerability: Vulnerability,
    results: list[ReachabilityResult],
) -> ReachabilityResult | None:

    identifier = (
        vulnerability.cve_id
        or vulnerability.advisory_id
        or vulnerability.package_name
    )

    for result in results:

        if result.vulnerability_id == identifier:

            return result

    return None


def calculate_risk(
    vulnerability: Vulnerability,
    reachability: ReachabilityResult | None,
) -> RiskAssessment:

    score = SEVERITY_BASE.get(
        vulnerability.severity,
        10.0,
    )

    evidence: list[str] = []

    evidence.append(
        f"Base severity score: {score:.1f}"
    )

    # -------------------------------------------------------
    # CVSS
    # -------------------------------------------------------

    if vulnerability.cvss_score is not None:

        cvss_component = (
            vulnerability.cvss_score / 10.0
        ) * 100.0

        score = (
            score * 0.60
            + cvss_component * 0.40
        )

        evidence.append(
            f"CVSS score: "
            f"{vulnerability.cvss_score:.1f}"
        )

    # -------------------------------------------------------
    # EPSS
    # -------------------------------------------------------

    if vulnerability.epss_score is not None:

        epss_bonus = (
            vulnerability.epss_score
            * 20.0
        )

        score += epss_bonus

        evidence.append(
            f"EPSS contribution: "
            f"{epss_bonus:.1f}"
        )

    # -------------------------------------------------------
    # Reachability
    # -------------------------------------------------------

    if reachability:

        if reachability.status == "REACHABLE":

            score += 15

            evidence.append(
                "Vulnerable dependency is directly "
                "referenced by application code."
            )

        elif (
            reachability.status
            == "INDETERMINATE_DYNAMIC"
        ):

            score += 5

            evidence.append(
                "Static analysis could not establish "
                "reachability with confidence."
            )

        elif reachability.status == "UNREACHABLE":

            score -= 15

            evidence.append(
                "No direct application usage was found."
            )

        else:

            evidence.append(
                "Reachability was not analyzed."
            )

    # -------------------------------------------------------
    # Patch availability
    # -------------------------------------------------------

    if vulnerability.patched_version:

        score += 3

        evidence.append(
            f"Known patched version: "
            f"{vulnerability.patched_version}"
        )

    else:

        evidence.append(
            "No patched version was identified."
        )

    score = max(
        0.0,
        min(
            100.0,
            score,
        ),
    )

    # -------------------------------------------------------
    # Risk band
    # -------------------------------------------------------

    if score >= 85:
        severity = "CRITICAL"

    elif score >= 70:
        severity = "HIGH"

    elif score >= 40:
        severity = "MEDIUM"

    else:
        severity = "LOW"

    reasoning = (
        f"Risk score {score:.1f}. "
        f"Original vulnerability severity "
        f"was {vulnerability.severity}. "
        f"{'Reachable application code was found.' if reachability and reachability.status == 'REACHABLE' else 'Direct reachability was not established.'}"
    )

    return RiskAssessment(
        vulnerability_id=(
            vulnerability.cve_id
            or vulnerability.advisory_id
            or vulnerability.package_name
        ),
        risk_score=score,
        severity=severity,
        reasoning=reasoning,
        evidence=evidence,
    )


def risk_agent(
    state: AegisState,
) -> dict[str, Any]:

    vulnerabilities = state.get(
        "vulnerabilities",
        [],
    )

    reachability = state.get(
        "reachability",
        [],
    )

    assessments: list[RiskAssessment] = []

    for vulnerability in vulnerabilities:

        reachability_result = _find_reachability(
            vulnerability,
            reachability,
        )

        assessment = calculate_risk(
            vulnerability,
            reachability_result,
        )

        assessments.append(
            assessment
        )

    assessments.sort(
        key=lambda item: item.risk_score,
        reverse=True,
    )

    critical = sum(
        1
        for item in assessments
        if item.severity == "CRITICAL"
    )

    high = sum(
        1
        for item in assessments
        if item.severity == "HIGH"
    )

    return {
        "risk_assessments": assessments,
        "audit_log": [
            (
                "RiskAgent: scored "
                f"{len(assessments)} vulnerabilities; "
                f"{critical} critical and "
                f"{high} high risk"
            )
        ],
    }