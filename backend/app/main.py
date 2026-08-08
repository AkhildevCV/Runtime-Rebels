from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path
from typing import Any

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

try:
    from backend.app.state.state import AegisState
except ModuleNotFoundError:
    from app.state.state import AegisState

# ============================================================
# Agents
# ============================================================

try:
    from backend.app.agents.scanner import scanner_agent
    from backend.app.agents.project import dependency_agent
    from backend.app.agents.sbom import sbom_agent
    from backend.app.agents.vulnerability import vulnerability_agent
    from backend.app.agents.reachability import reachability_agent
    from backend.app.agents.license import license_agent
    from backend.app.agents.risk import risk_agent
    from backend.app.agents.remediation import remediation_agent
    from backend.app.agents.qa import qa_agent
    from backend.app.agents.audit import audit_agent
    from backend.app.agents.release import release_agent
except ModuleNotFoundError:
    from app.agents.scanner import scanner_agent
    from app.agents.project import dependency_agent
    from app.agents.sbom import sbom_agent
    from app.agents.vulnerability import vulnerability_agent
    from app.agents.reachability import reachability_agent
    from app.agents.license import license_agent
    from app.agents.risk import risk_agent
    from app.agents.remediation import remediation_agent
    from app.agents.qa import qa_agent
    from app.agents.audit import audit_agent
    from app.agents.release import release_agent


# ============================================================
# Configuration
# ============================================================

MAX_QA_RETRIES = 2


# ============================================================
# Logging
# ============================================================

def log(message: str) -> None:
    print(f"[AEGIS] {message}")


# ============================================================
# Audit helper
# ============================================================

def audit_entry(
    state: AegisState,
    message: str,
) -> str:
    return (
        f"[pipeline={state['pipeline_id']}] "
        f"{message}"
    )


# ============================================================
# Initial state
# ============================================================

def create_initial_state(
    repository_path: Path,
) -> AegisState:

    return {
        # ----------------------------------------------------
        # Pipeline
        # ----------------------------------------------------

        "pipeline_id": str(uuid.uuid4()),

        # ----------------------------------------------------
        # Repository
        # ----------------------------------------------------

        "repository_url": None,
        "local_path": str(repository_path),
        "branch": None,
        "commit_sha": None,

        "repository": None,

        # ----------------------------------------------------
        # Scanner
        # ----------------------------------------------------

        "files": [],
        "dependencies": [],
        "sbom": None,
        "vulnerabilities": [],
        "project_analysis": None,
        "scanner_warnings": [],

        # ----------------------------------------------------
        # Reachability
        # ----------------------------------------------------

        "reachability": [],

        # ----------------------------------------------------
        # Risk
        # ----------------------------------------------------

        "risk_assessments": [],

        # ----------------------------------------------------
        # Remediation
        # ----------------------------------------------------

        "patches": [],

        # ----------------------------------------------------
        # QA
        # ----------------------------------------------------

        "test_results": [],
        "tests_passed": False,
        "retry_count": 0,

        # ----------------------------------------------------
        # Human approval
        # ----------------------------------------------------

        "approval_required": False,
        "approved": None,

        # ----------------------------------------------------
        # Release
        # ----------------------------------------------------

        "pr_url": None,

        # ----------------------------------------------------
        # Audit
        # ----------------------------------------------------

        "audit_log": [],
    }


# ============================================================
# Agent Nodes
# ============================================================

def scanner_node(
    state: AegisState,
) -> dict[str, Any]:

    log("SCANNER agent started")

    result = scanner_agent(state)

    log("SCANNER agent finished")

    return result


def dependency_node(
    state: AegisState,
) -> dict[str, Any]:

    log("DEPENDENCY agent started")

    result = dependency_agent(state)

    log("DEPENDENCY agent finished")

    return result


def sbom_node(
    state: AegisState,
) -> dict[str, Any]:

    log("SBOM agent started")

    result = sbom_agent(state)

    log("SBOM agent finished")

    return result


def vulnerability_node(
    state: AegisState,
) -> dict[str, Any]:

    log("VULNERABILITY agent started")

    result = vulnerability_agent(state)

    log("VULNERABILITY agent finished")

    return result


def reachability_node(
    state: AegisState,
) -> dict[str, Any]:

    log("REACHABILITY agent started")

    result = reachability_agent(state)

    log("REACHABILITY agent finished")

    return result


def license_node(
    state: AegisState,
) -> dict[str, Any]:

    log("LICENSE agent started")

    result = license_agent(state)

    log("LICENSE agent finished")

    return result


def risk_node(
    state: AegisState,
) -> dict[str, Any]:

    log("RISK agent started")

    result = risk_agent(state)

    log("RISK agent finished")

    return result


def remediation_node(
    state: AegisState,
) -> dict[str, Any]:

    log("REMEDIATION agent started")

    result = remediation_agent(state)

    log("REMEDIATION agent finished")

    return result


def qa_node(
    state: AegisState,
) -> dict[str, Any]:

    log("QA agent started")

    result = qa_agent(state)

    log("QA agent finished")

    return result


def audit_node(
    state: AegisState,
) -> dict[str, Any]:

    log("AUDIT agent started")

    result = audit_agent(state)

    log("AUDIT agent finished")

    return result


def release_node(
    state: AegisState,
) -> dict[str, Any]:

    log("RELEASE agent started")

    result = release_agent(state)

    log("RELEASE agent finished")

    return result


# ============================================================
# QA Router
# ============================================================

def qa_router(
    state: AegisState,
) -> str:

    if state["tests_passed"]:

        log(
            "QA result: PASS -> AUDIT"
        )

        return "audit"

    retry_count = state["retry_count"]

    if retry_count < MAX_QA_RETRIES:

        log(
            "QA result: FAIL -> "
            f"REMEDIATION retry "
            f"{retry_count + 1}/{MAX_QA_RETRIES}"
        )

        return "remediation"

    log(
        "QA result: FAIL -> "
        "maximum retries reached"
    )

    return "stop"


# ============================================================
# Audit Router
# ============================================================

def audit_router(
    state: AegisState,
) -> str:

    if state["approval_required"]:

        log(
            "AUDIT requires human approval"
        )

        return "approval"

    log(
        "AUDIT passed without human approval "
        "-> RELEASE"
    )

    return "release"


# ============================================================
# Human Approval
# ============================================================

def approval_node(
    state: AegisState,
) -> dict[str, Any]:

    """
    Pause the LangGraph workflow.

    The graph will resume when the caller supplies:

        Command(resume=True)

    or:

        Command(resume=False)
    """

    print()
    print("=" * 60)
    print(" HUMAN APPROVAL REQUIRED")
    print("=" * 60)

    print()

    print(
        f"Vulnerabilities : "
        f"{len(state['vulnerabilities'])}"
    )

    print(
        f"Risk assessments: "
        f"{len(state['risk_assessments'])}"
    )

    print(
        f"Patch proposals : "
        f"{len(state['patches'])}"
    )

    print()

    # --------------------------------------------------------
    # LangGraph interrupt
    # --------------------------------------------------------

    decision = interrupt(
        {
            "type": "security_approval",
            "message": (
                "AegisChain requires human approval "
                "before releasing remediation."
            ),
            "pipeline_id": state["pipeline_id"],
            "repository": state["local_path"],
            "vulnerabilities": len(
                state["vulnerabilities"]
            ),
            "patches": len(
                state["patches"]
            ),
        }
    )

    approved = bool(decision)

    if approved:

        log("Human approval: APPROVED")

        return {
            "approved": True,
            "audit_log": [
                audit_entry(
                    state,
                    "Human approval granted.",
                )
            ],
        }

    log("Human approval: REJECTED")

    return {
        "approved": False,
        "audit_log": [
            audit_entry(
                state,
                "Human approval rejected.",
            )
        ],
    }


# ============================================================
# Approval Router
# ============================================================

def approval_router(
    state: AegisState,
) -> str:

    if state["approved"] is True:

        return "release"

    return "stop"


# ============================================================
# Stop
# ============================================================

def stop_node(
    state: AegisState,
) -> dict[str, Any]:

    log("AegisChain pipeline stopped")

    return {
        "audit_log": [
            audit_entry(
                state,
                "Pipeline stopped.",
            )
        ]
    }


# ============================================================
# Build LangGraph
# ============================================================

def build_graph():

    """
    Build the complete AegisChain LangGraph.

    Important:

        Reachability
        and
        License

    are independent branches and can execute
    after Vulnerability analysis.

    LangGraph manages the state synchronization.
    """

    graph = StateGraph(AegisState)

    # ========================================================
    # Nodes
    # ========================================================

    graph.add_node(
        "scanner",
        scanner_node,
    )

    graph.add_node(
        "dependency",
        dependency_node,
    )

    graph.add_node(
        "sbom",
        sbom_node,
    )

    graph.add_node(
        "vulnerability",
        vulnerability_node,
    )

    graph.add_node(
        "reachability",
        reachability_node,
    )

    graph.add_node(
        "license",
        license_node,
    )

    graph.add_node(
        "risk",
        risk_node,
    )

    graph.add_node(
        "remediation",
        remediation_node,
    )

    graph.add_node(
        "qa",
        qa_node,
    )

    graph.add_node(
        "audit",
        audit_node,
    )

    graph.add_node(
        "approval",
        approval_node,
    )

    graph.add_node(
        "release",
        release_node,
    )

    graph.add_node(
        "stop",
        stop_node,
    )

    # ========================================================
    # Linear pipeline
    # ========================================================

    graph.add_edge(
        START,
        "scanner",
    )

    graph.add_edge(
        "scanner",
        "dependency",
    )

    graph.add_edge(
        "dependency",
        "sbom",
    )

    graph.add_edge(
        "sbom",
        "vulnerability",
    )

    # ========================================================
    # Parallel analysis
    # ========================================================

    graph.add_edge(
        "vulnerability",
        "reachability",
    )

    graph.add_edge(
        "vulnerability",
        "license",
    )

    # ========================================================
    # Synchronization barrier
    #
    # Risk runs only after both:
    #
    #   reachability
    #   license
    #
    # have completed.
    # ========================================================

    graph.add_edge(
        [
            "reachability",
            "license",
        ],
        "risk",
    )

    # ========================================================
    # Remediation
    # ========================================================

    graph.add_edge(
        "risk",
        "remediation",
    )

    # ========================================================
    # QA
    # ========================================================

    graph.add_edge(
        "remediation",
        "qa",
    )

    # ========================================================
    # QA conditional routing
    # ========================================================

    graph.add_conditional_edges(
        "qa",
        qa_router,
        {
            "remediation": "remediation",
            "audit": "audit",
            "stop": "stop",
        },
    )

    # ========================================================
    # Audit conditional routing
    # ========================================================

    graph.add_conditional_edges(
        "audit",
        audit_router,
        {
            "approval": "approval",
            "release": "release",
        },
    )

    # ========================================================
    # Human approval
    # ========================================================

    graph.add_conditional_edges(
        "approval",
        approval_router,
        {
            "release": "release",
            "stop": "stop",
        },
    )

    # ========================================================
    # End states
    # ========================================================

    graph.add_edge(
        "release",
        END,
    )

    graph.add_edge(
        "stop",
        END,
    )

    # ========================================================
    # Checkpointer
    # ========================================================

    checkpointer = MemorySaver()

    return graph.compile(
        checkpointer=checkpointer
    )


# ============================================================
# Save final state
# ============================================================

def serialize_state(
    value: Any,
) -> Any:

    if hasattr(value, "model_dump"):

        return value.model_dump()

    if isinstance(value, list):

        return [
            serialize_state(item)
            for item in value
        ]

    if isinstance(value, dict):

        return {
            key: serialize_state(item)
            for key, item in value.items()
        }

    return value


def save_state(
    state: AegisState,
    output_path: Path,
) -> None:

    output_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    data = serialize_state(state)

    output_path.write_text(
        json.dumps(
            data,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    log(
        f"State saved -> {output_path}"
    )


# ============================================================
# Final Report
# ============================================================

def print_final_report(
    state: AegisState,
) -> None:

    print()
    print("=" * 60)
    print(" AEGISCHAIN FINAL REPORT")
    print("=" * 60)

    print()

    print(
        f"Pipeline ID       : "
        f"{state['pipeline_id']}"
    )

    print(
        f"Repository        : "
        f"{state['local_path']}"
    )

    print(
        f"Files             : "
        f"{len(state['files'])}"
    )

    print(
        f"Dependencies      : "
        f"{len(state['dependencies'])}"
    )

    print(
        f"Vulnerabilities   : "
        f"{len(state['vulnerabilities'])}"
    )

    print(
        f"Reachability      : "
        f"{len(state['reachability'])}"
    )

    print(
        f"Risk assessments  : "
        f"{len(state['risk_assessments'])}"
    )

    print(
        f"Patch proposals   : "
        f"{len(state['patches'])}"
    )

    print(
        f"Tests passed      : "
        f"{state['tests_passed']}"
    )

    print(
        f"Approval required : "
        f"{state['approval_required']}"
    )

    print(
        f"Approved          : "
        f"{state['approved']}"
    )

    print(
        f"Pull request      : "
        f"{state['pr_url']}"
    )

    if state["scanner_warnings"]:

        print()
        print("WARNINGS")
        print("-" * 60)

        for warning in state["scanner_warnings"]:
            print(f"- {warning}")

    if state["audit_log"]:

        print()
        print("AUDIT LOG")
        print("-" * 60)

        for entry in state["audit_log"]:
            print(f"- {entry}")

    print()
    print("=" * 60)


# ============================================================
# CLI
# ============================================================

def parse_arguments():

    parser = argparse.ArgumentParser(
        description=(
            "AegisChain - autonomous "
            "software supply-chain security"
        )
    )

    parser.add_argument(
        "repository",
        help=(
            "Repository/project directory "
            "to analyze"
        ),
    )

    parser.add_argument(
        "--output",
        "-o",
        default="aegis-result.json",
        help=(
            "Output JSON state file"
        ),
    )

    return parser.parse_args()


# ============================================================
# Main
# ============================================================

def main() -> int:

    args = parse_arguments()

    # --------------------------------------------------------
    # Validate repository
    # --------------------------------------------------------

    repository_path = (
        Path(args.repository)
        .expanduser()
        .resolve()
    )

    if not repository_path.exists():

        print(
            f"ERROR: Path does not exist:\n"
            f"{repository_path}"
        )

        return 1

    if not repository_path.is_dir():

        print(
            f"ERROR: Not a directory:\n"
            f"{repository_path}"
        )

        return 1

    # --------------------------------------------------------
    # Header
    # --------------------------------------------------------

    print()
    print("=" * 60)
    print(" AEGISCHAIN")
    print(" Autonomous Supply-Chain Security Platform")
    print("=" * 60)

    print()
    print(
        f"Repository: {repository_path}"
    )

    # --------------------------------------------------------
    # Initial state
    # --------------------------------------------------------

    initial_state = create_initial_state(
        repository_path
    )

    # --------------------------------------------------------
    # Build graph
    # --------------------------------------------------------

    log("Building LangGraph workflow")

    workflow = build_graph()

    # --------------------------------------------------------
    # Thread ID
    # --------------------------------------------------------

    thread_id = initial_state[
        "pipeline_id"
    ]

    config = {
        "configurable": {
            "thread_id": thread_id,
        }
    }

    # --------------------------------------------------------
    # Execute
    # --------------------------------------------------------

    log("Starting AegisChain")

    try:

        result = workflow.invoke(
            initial_state,
            config=config,
        )

    except KeyboardInterrupt:

        print()
        log("Pipeline interrupted")

        return 130

    except Exception as exc:

        print()
        print("=" * 60)
        print(" PIPELINE ERROR")
        print("=" * 60)

        print()
        print(
            f"{type(exc).__name__}: {exc}"
        )

        return 1

    # --------------------------------------------------------
    # Check if graph paused
    # --------------------------------------------------------

    if "__interrupt__" in result:

        print()
        print("=" * 60)
        print(" PIPELINE PAUSED")
        print("=" * 60)

        print()
        print(
            "AegisChain is waiting for human approval."
        )

        print()
        print(
            "The LangGraph checkpoint has preserved "
            "the current state."
        )

        print()

        answer = input(
            "Approve release? [y/N]: "
        ).strip().lower()

        approved = answer in {
            "y",
            "yes",
        }

        # ----------------------------------------------------
        # Resume graph
        # ----------------------------------------------------

        log(
            "Resuming LangGraph workflow"
        )

        result = workflow.invoke(
            Command(
                resume=approved
            ),
            config=config,
        )

    # --------------------------------------------------------
    # Save state
    # --------------------------------------------------------

    save_state(
        result,
        Path(args.output),
    )

    # --------------------------------------------------------
    # Final report
    # --------------------------------------------------------

    print_final_report(
        result
    )

    return 0


# ============================================================
# Entry Point
# ============================================================

if __name__ == "__main__":
    sys.exit(main())