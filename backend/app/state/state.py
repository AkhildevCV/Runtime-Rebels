from __future__ import annotations

import operator
from typing import Annotated, Optional, TypedDict

from .models import (
    ApprovalRequest,
    ApprovalResult,
    CodeAnalysisResult,
    Dependency,
    DependencyGraph,
    FileInfo,
    LicenseComplianceResult,
    PatchDraft,
    ProjectAnalysis,
    PullRequestInfo,
    ReachabilityResult,
    ReleaseDecision,
    RemediationPlan,
    RepositoryInfo,
    RiskAssessment,
    SBOM,
    SecurityReport,
    TestResult,
    ValidationResult,
    Vulnerability,
)


class AegisState(TypedDict, total=False):

    # ========================================================
    # Pipeline / Run
    # ========================================================

    pipeline_id: str

    pipeline_status: str

    started_at: Optional[str]

    completed_at: Optional[str]

    current_agent: Optional[str]


    # ========================================================
    # Repository
    # ========================================================

    repository_url: Optional[str]

    local_path: str

    branch: Optional[str]

    commit_sha: Optional[str]

    repository: Optional[RepositoryInfo]


    # ========================================================
    # Scanner
    # ========================================================

    files: list[FileInfo]

    scanner_warnings: Annotated[
        list[str],
        operator.add,
    ]


    # ========================================================
    # Project Intelligence
    # ========================================================

    project_analysis: Optional[ProjectAnalysis]


    # ========================================================
    # Dependencies
    # ========================================================

    dependencies: list[Dependency]

    dependency_graph: Optional[DependencyGraph]


    # ========================================================
    # SBOM
    # ========================================================

    sbom: Optional[SBOM]


    # ========================================================
    # Vulnerability Intelligence
    # ========================================================

    vulnerabilities: list[Vulnerability]

    vulnerability_warnings: Annotated[
        list[str],
        operator.add,
    ]


    # ========================================================
    # Static / AST Code Analysis
    # ========================================================

    code_analysis: Optional[CodeAnalysisResult]

    code_analysis_warnings: Annotated[
        list[str],
        operator.add,
    ]


    # ========================================================
    # Reachability
    # ========================================================

    reachability: list[ReachabilityResult]


    # ========================================================
    # License Compliance
    # ========================================================

    license_compliance: Optional[
        LicenseComplianceResult
    ]


    # ========================================================
    # Risk
    # ========================================================

    risk_assessments: list[RiskAssessment]

    overall_risk_score: float


    # ========================================================
    # Remediation
    # ========================================================

    remediation_plans: list[RemediationPlan]

    patches: Annotated[
        list[PatchDraft],
        operator.add,
    ]


    # ========================================================
    # Testing
    # ========================================================

    test_results: Annotated[
        list[TestResult],
        operator.add,
    ]

    validation_results: Annotated[
        list[ValidationResult],
        operator.add,
    ]

    tests_passed: bool


    # ========================================================
    # Retry / Recovery
    # ========================================================

    retry_count: int

    max_retries: int

    failed_agents: Annotated[
        list[str],
        operator.add,
    ]

    errors: Annotated[
        list[str],
        operator.add,
    ]


    # ========================================================
    # Human Approval
    # ========================================================

    approval_required: bool

    approval_request: Optional[
        ApprovalRequest
    ]

    approved: Optional[bool]

    approval_result: Optional[
        ApprovalResult
    ]


    # ========================================================
    # Pull Request
    # ========================================================

    pull_request: Optional[
        PullRequestInfo
    ]

    pr_url: Optional[str]


    # ========================================================
    # Release
    # ========================================================

    release_decision: Optional[
        ReleaseDecision
    ]


    # ========================================================
    # Security Report
    # ========================================================

    security_report: Optional[
        SecurityReport
    ]


    # ========================================================
    # Artifacts
    # ========================================================

    artifacts: Annotated[
        list[str],
        operator.add,
    ]


    # ========================================================
    # Audit
    # ========================================================

    audit_log: Annotated[
        list[str],
        operator.add,
    ]