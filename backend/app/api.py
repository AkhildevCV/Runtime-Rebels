from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


app = FastAPI(
    title="AegisChain API",
    description=(
        "Frontend-facing REST API for the AegisChain supply-chain "
        "security pipeline."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


DEFAULT_STATE_PATH = Path(
    os.getenv(
        "AEGIS_RESULT_PATH",
        "aegis-result.json",
    )
)


def _load_state_file(
    state_path: Path | None = None,
) -> dict[str, Any]:

    path = state_path or DEFAULT_STATE_PATH

    if not path.exists():
        raise HTTPException(
            status_code=404,
            detail=(
                "No AegisChain result file is available. "
                "Run the pipeline with python -m app.main <repo-path> "
                "before hitting the API."
            ),
        )

    try:
        return json.loads(
            path.read_text(
                encoding="utf-8",
            )
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Could not parse AegisChain result JSON: {exc}",
        ) from exc


@app.get("/")
def api_root() -> dict[str, Any]:
    return {
        "service": "AegisChain",
        "status": "online",
        "docs": "/docs",
        "openapi": "/openapi.json",
        "routes": {
            "state": "/api/state",
            "summary": "/api/state/summary",
            "dependencies": "/api/state/dependencies",
            "vulnerabilities": "/api/state/vulnerabilities",
            "reachability": "/api/state/reachability",
            "risk": "/api/state/risk",
            "patches": "/api/state/patches",
            "tests": "/api/state/tests",
            "audit": "/api/state/audit",
        },
    }


@app.get("/api/health")
def health() -> dict[str, Any]:
    path = DEFAULT_STATE_PATH.resolve()
    exists = path.exists()

    return {
        "status": "ok",
        "service": "AegisChain",
        "state_file": str(path),
        "state_file_exists": exists,
    }


@app.get("/api/state")
def get_state() -> dict[str, Any]:
    return _load_state_file()


@app.get("/api/state/summary")
def get_summary() -> dict[str, Any]:
    state = _load_state_file()

    return {
        "pipeline_id": state.get("pipeline_id"),
        "repository": state.get("local_path"),
        "repository_url": state.get("repository_url"),
        "branch": state.get("branch"),
        "commit_sha": state.get("commit_sha"),
        "files": len(state.get("files", []) or []),
        "dependencies": len(state.get("dependencies", []) or []),
        "vulnerabilities": len(state.get("vulnerabilities", []) or []),
        "reachability": len(state.get("reachability", []) or []),
        "risk_assessments": len(state.get("risk_assessments", []) or []),
        "patches": len(state.get("patches", []) or []),
        "test_results": len(state.get("test_results", []) or []),
        "tests_passed": bool(state.get("tests_passed")),
        "approval_required": bool(state.get("approval_required")),
        "approved": state.get("approved"),
        "pr_url": state.get("pr_url"),
        "audit_log": state.get("audit_log", []) or [],
        "scanner_warnings": state.get("scanner_warnings", []) or [],
    }


@app.get("/api/state/dependencies")
def get_dependencies() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("dependencies", []) or []),
        "items": state.get("dependencies", []) or [],
    }


@app.get("/api/state/vulnerabilities")
def get_vulnerabilities() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("vulnerabilities", []) or []),
        "items": state.get("vulnerabilities", []) or [],
    }


@app.get("/api/state/reachability")
def get_reachability() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("reachability", []) or []),
        "items": state.get("reachability", []) or [],
    }


@app.get("/api/state/risk")
def get_risk() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("risk_assessments", []) or []),
        "items": state.get("risk_assessments", []) or [],
    }


@app.get("/api/state/patches")
def get_patches() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("patches", []) or []),
        "items": state.get("patches", []) or [],
    }


@app.get("/api/state/tests")
def get_tests() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("test_results", []) or []),
        "passed": bool(state.get("tests_passed")),
        "items": state.get("test_results", []) or [],
    }


@app.get("/api/state/audit")
def get_audit() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("audit_log", []) or []),
        "items": state.get("audit_log", []) or [],
    }


@app.get("/api/state/files")
def get_files() -> dict[str, Any]:
    state = _load_state_file()
    return {
        "count": len(state.get("files", []) or []),
        "items": state.get("files", []) or [],
    }


@app.get("/api/state/license")
def get_license() -> dict[str, Any]:
    state = _load_state_file()
    deps = state.get("dependencies", []) or []
    licenses = []
    for dep in deps:
        licenses.append(
            {
                "name": dep.get("name"),
                "version": dep.get("version"),
                "ecosystem": dep.get("ecosystem"),
                "license": dep.get("license"),
                "source_file": dep.get("source_file"),
            }
        )
    return {
        "count": len(licenses),
        "items": licenses,
    }
