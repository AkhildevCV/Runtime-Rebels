from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


# ============================================================
# Repository
# ============================================================

class RepositoryInfo(BaseModel):
    url: Optional[str] = None
    local_path: str

    name: str
    branch: Optional[str] = None
    commit_sha: Optional[str] = None

    is_git_repository: bool = False


# ============================================================
# Files
# ============================================================

class FileInfo(BaseModel):
    path: str
    extension: str
    size_bytes: int

    category: Literal[
        "SOURCE",
        "MANIFEST",
        "LOCKFILE",
        "CONFIG",
        "DOCUMENTATION",
        "TEST",
        "UNKNOWN",
    ]


# ============================================================
# Dependencies
# ============================================================

class Dependency(BaseModel):
    name: str
    version: Optional[str] = None

    ecosystem: str

    direct: bool = True

    dependency_type: Literal[
        "RUNTIME",
        "DEVELOPMENT",
        "OPTIONAL",
        "UNKNOWN",
    ] = "UNKNOWN"

    source_file: Optional[str] = None
    license: Optional[str] = None

    # Useful for dependency graph / package intelligence
    purl: Optional[str] = None


# ============================================================
# Dependency Graph
# ============================================================

class DependencyNode(BaseModel):
    name: str
    version: Optional[str] = None
    ecosystem: str

    direct: bool = False

    dependencies: list[str] = Field(
        default_factory=list
    )


class DependencyEdge(BaseModel):
    source: str
    target: str

    relationship: Literal[
        "DEPENDS_ON",
        "DEV_DEPENDS_ON",
        "OPTIONAL_DEPENDS_ON",
        "UNKNOWN",
    ] = "DEPENDS_ON"


class DependencyGraph(BaseModel):
    nodes: list[DependencyNode] = Field(
        default_factory=list
    )

    edges: list[DependencyEdge] = Field(
        default_factory=list
    )


# ============================================================
# Vulnerabilities
# ============================================================

class Vulnerability(BaseModel):
    cve_id: Optional[str] = None
    advisory_id: Optional[str] = None

    package_name: str

    current_version: Optional[str] = None
    patched_version: Optional[str] = None

    severity: Literal[
        "CRITICAL",
        "HIGH",
        "MEDIUM",
        "LOW",
        "UNKNOWN",
    ]

    cvss_score: Optional[float] = None
    epss_score: Optional[float] = None

    summary: Optional[str] = None

    source: str

    # Additional vulnerability intelligence
    aliases: list[str] = Field(
        default_factory=list
    )

    references: list[str] = Field(
        default_factory=list
    )

    affected_ranges: list[str] = Field(
        default_factory=list
    )


# ============================================================
# SBOM
# ============================================================

class SBOMComponent(BaseModel):
    name: str
    version: Optional[str] = None

    ecosystem: str

    purl: Optional[str] = None
    license: Optional[str] = None


class SBOM(BaseModel):
    format: Literal[
        "CYCLONEDX",
        "SPDX",
        "INTERNAL",
    ]

    version: str

    components: list[SBOMComponent] = Field(
        default_factory=list
    )


# ============================================================
# Project Analysis
# ============================================================

class ProjectAnalysis(BaseModel):
    project_type: str

    primary_language: Optional[str] = None

    ecosystems: list[str] = Field(
        default_factory=list
    )

    entry_points: list[str] = Field(
        default_factory=list
    )

    build_system: Optional[str] = None

    test_framework: Optional[str] = None

    security_notes: list[str] = Field(
        default_factory=list
    )


# ============================================================
# Code Analysis
# ============================================================

class CodeSymbol(BaseModel):
    name: str

    symbol_type: Literal[
        "FUNCTION",
        "METHOD",
        "CLASS",
        "VARIABLE",
        "IMPORT",
        "MODULE",
        "UNKNOWN",
    ]

    file_path: str

    line_start: Optional[int] = None
    line_end: Optional[int] = None

    language: Optional[str] = None


class CodeCall(BaseModel):
    caller: str
    callee: str

    file_path: str

    line: Optional[int] = None

    resolved: bool = False


class CodeAnalysisResult(BaseModel):
    language: str

    files_analyzed: int = 0

    symbols: list[CodeSymbol] = Field(
        default_factory=list
    )

    calls: list[CodeCall] = Field(
        default_factory=list
    )

    imports: list[str] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )


# ============================================================
# Reachability
# ============================================================

class ReachabilityResult(BaseModel):
    vulnerability_id: str

    status: Literal[
        "REACHABLE",
        "UNREACHABLE",
        "INDETERMINATE_DYNAMIC",
        "NOT_ANALYZED",
    ]

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )

    call_path: list[str] = Field(
        default_factory=list
    )

    evidence: list[str] = Field(
        default_factory=list
    )


# ============================================================
# License Compliance
# ============================================================

class LicenseFinding(BaseModel):
    package_name: str

    version: Optional[str] = None

    license: Optional[str] = None

    status: Literal[
        "COMPLIANT",
        "WARNING",
        "VIOLATION",
        "UNKNOWN",
    ]

    reason: str

    source_file: Optional[str] = None


class LicenseComplianceResult(BaseModel):
    compliant: bool

    findings: list[LicenseFinding] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )


# ============================================================
# Risk
# ============================================================

class RiskAssessment(BaseModel):
    vulnerability_id: str

    risk_score: float = Field(
        ge=0.0,
        le=100.0,
    )

    severity: Literal[
        "CRITICAL",
        "HIGH",
        "MEDIUM",
        "LOW",
    ]

    reasoning: str

    evidence: list[str] = Field(
        default_factory=list
    )

    # Factors used by the deterministic risk engine
    exploitability_score: float = 0.0
    reachability_score: float = 0.0
    exposure_score: float = 0.0


# ============================================================
# Remediation
# ============================================================

class PatchDraft(BaseModel):
    vulnerability_id: str

    strategy: Literal[
        "VERSION_BUMP",
        "CODE_REFACTOR",
        "MITIGATION_WRAPPER",
    ]

    file_path: Optional[str] = None

    original_code_snippet: Optional[str] = None
    patched_code_snippet: Optional[str] = None

    diff: Optional[str] = None

    rationale: str

    confidence: float = Field(
        default=0.0,
        ge=0.0,
        le=1.0,
    )


class RemediationPlan(BaseModel):
    vulnerability_id: str

    priority: Literal[
        "CRITICAL",
        "HIGH",
        "MEDIUM",
        "LOW",
    ]

    recommended_strategy: Literal[
        "VERSION_BUMP",
        "CODE_REFACTOR",
        "MITIGATION_WRAPPER",
        "NO_ACTION",
    ]

    target_version: Optional[str] = None

    affected_files: list[str] = Field(
        default_factory=list
    )

    reasoning: str

    requires_human_approval: bool = False


# ============================================================
# Testing
# ============================================================

class TestResult(BaseModel):
    passed: bool

    command: str

    exit_code: int

    stdout: str = ""
    stderr: str = ""

    duration_seconds: float = 0.0

    tests_total: int = 0
    tests_passed: int = 0
    tests_failed: int = 0

    environment: Optional[str] = None


class ValidationResult(BaseModel):
    passed: bool

    checks: list[str] = Field(
        default_factory=list
    )

    failures: list[str] = Field(
        default_factory=list
    )

    warnings: list[str] = Field(
        default_factory=list
    )


# ============================================================
# Approval
# ============================================================

class ApprovalRequest(BaseModel):
    required: bool

    reason: str

    risk_score: Optional[float] = None

    vulnerability_ids: list[str] = Field(
        default_factory=list
    )


class ApprovalResult(BaseModel):
    approved: Optional[bool] = None

    reviewer: Optional[str] = None

    reason: Optional[str] = None

    timestamp: Optional[str] = None


# ============================================================
# Pull Request
# ============================================================

class PullRequestInfo(BaseModel):
    created: bool = False

    url: Optional[str] = None

    number: Optional[int] = None

    branch: Optional[str] = None

    title: Optional[str] = None

    description: Optional[str] = None


# ============================================================
# Release
# ============================================================

class ReleaseDecision(BaseModel):
    status: Literal[
        "APPROVED",
        "REJECTED",
        "BLOCKED",
        "PENDING",
    ]

    reason: str

    risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
    )

    requires_human_approval: bool = False


# ============================================================
# Security Report
# ============================================================

class SecurityReport(BaseModel):
    repository: str

    overall_risk_score: float = Field(
        default=0.0,
        ge=0.0,
        le=100.0,
    )

    vulnerabilities_total: int = 0

    critical_count: int = 0
    high_count: int = 0
    medium_count: int = 0
    low_count: int = 0

    reachable_vulnerabilities: int = 0

    license_violations: int = 0

    tests_passed: bool = False

    summary: str = ""

    recommendations: list[str] = Field(
        default_factory=list
    )


# ============================================================
# Scanner Result
# ============================================================

class ScannerResult(BaseModel):
    repository: RepositoryInfo

    files: list[FileInfo] = Field(
        default_factory=list
    )

    dependencies: list[Dependency] = Field(
        default_factory=list
    )

    vulnerabilities: list[Vulnerability] = Field(
        default_factory=list
    )

    sbom: Optional[SBOM] = None

    project_analysis: Optional[ProjectAnalysis] = None

    warnings: list[str] = Field(
        default_factory=list
    )