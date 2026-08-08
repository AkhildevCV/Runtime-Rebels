# AegisChain

### AI-Powered Supply Chain Security for AI-Generated Software

AegisChain is a **multi-agent security pipeline** that analyzes a software repository, identifies vulnerable dependencies, determines whether vulnerabilities are actually reachable, assesses risk, generates remediation patches, validates those patches through real tests, and prepares the changes for human approval.

> **Core idea:** In an AI-generated software world, generating code is becoming cheap. **Proving that generated software is safe is the harder problem.** AegisChain adds an evidence-driven security and validation layer between generated code and production.

---

## Architecture

```text
                    ┌──────────────────────┐
                    │    Target Repository │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │     Scanner Agent    │
                    │ Files / Dependencies │
                    └──────────┬───────────┘
                               │
                ┌──────────────┴──────────────┐
                ▼                             ▼
       ┌─────────────────┐          ┌─────────────────┐
       │ License Agent   │          │ Vulnerability   │
       │                 │          │ Agent           │
       └────────┬────────┘          └────────┬────────┘
                │                            │
                └──────────────┬─────────────┘
                               ▼
                    ┌──────────────────────┐
                    │ Reachability Agent   │
                    │ Is the CVE actually  │
                    │ reachable/exploitable│
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │    Risk Agent        │
                    │ Evidence-based risk  │
                    │ assessment            │
                    └──────────┬───────────┘
                               │
                         Risk requires
                         remediation?
                               │
                               ▼
                    ┌──────────────────────┐
                    │ Remediation Agent    │
                    │ Generate PatchDraft  │
                    └──────────┬───────────┘
                               │
                               ▼
                    ┌──────────────────────┐
                    │     QA Agent         │
                    │ Apply patch in temp  │
                    │ copy + run tests     │
                    └──────────┬───────────┘
                               │
                         Tests pass?
                         ┌─────┴─────┐
                        NO          YES
                         │            │
                         ▼            ▼
                    Retry/Review   PR Manager
                                      │
                                      ▼
                              Human Approval
                                      │
                                      ▼
                              Commit / Release
```

### LangGraph State Flow

AegisChain uses a shared `AegisState` to move evidence between agents rather than letting each agent operate independently.

```text
Scan
 ↓
Dependencies + Vulnerabilities
 ↓
License Analysis + Reachability
 ↓
Risk Assessment
 ↓
Remediation
 ↓
QA Validation
 ↓
PR Preparation
 ↓
Human Approval
```

The system **does not autonomously merge or deploy changes**.

---

## Agents

| Agent             | Responsibility                                                        |
| ----------------- | --------------------------------------------------------------------- |
| **Scanner**       | Repository files, dependencies and project metadata                   |
| **Vulnerability** | Identify known dependency vulnerabilities                             |
| **License**       | Analyze dependency licensing information                              |
| **Reachability**  | Determine whether vulnerable components are actually reachable        |
| **Risk**          | Combine vulnerability and contextual evidence into a risk assessment  |
| **Remediation**   | Generate structured patch proposals                                   |
| **QA**            | Apply patches to an isolated temporary copy and execute project tests |
| **PR Manager**    | Prepare GitHub changes/PR workflow                                    |
| **Release**       | Controls the final release workflow with human approval               |

---

## Tools

AegisChain combines agents with deterministic engineering tools:

```text
Repository Scanner
       │
       ├── Dependency analysis
       ├── Vulnerability databases
       ├── License analysis
       ├── Code/reachability analysis
       ├── Git/GitHub integration
       ├── Patch application
       └── Test execution
```

The LLM is used for reasoning where appropriate, while actual patch validation is performed by executing the project's tests.

---

# Running Locally

### 1. Install dependencies

```bash
git clone <repository>
cd AegisChain

pip install -r backend/requirements.txt
```

### 2. Configure environment

Create your environment variables as required by the project:

```bash
GEMINI_API_KEY=your_key
GITHUB_TOKEN=your_token
```

### 3. Run the pipeline against a target repository

From the project root:

```bash
python -m backend.app.main <path-to-target-repository>
```

For example:

```bash
python -m backend.app.main ./test-repository
```

The pipeline produces the consolidated result:

```text
aegis-result.json
```

This contains the pipeline state, findings, risk assessments, patches, QA results and audit information.

---

# Run the API

From the project root:

```bash
uvicorn backend.app.api:app --reload
```

API:

```text
http://localhost:8000
```

Swagger documentation:

```text
http://localhost:8000/docs
```

---

# Dashboard

The dashboard communicates with the FastAPI backend:

```text
Dashboard
    │
    │ REST API
    ▼
FastAPI
    │
    ▼
aegis-result.json / pipeline state
```

Start the frontend using the frontend project's normal development command, for example:

```bash
npm install
npm run dev
```

Then configure the frontend API URL to:

```text
http://localhost:8000
```

---

# QA: The Critical Safety Layer

AegisChain's QA agent does **not simply ask an LLM whether a patch works**.

It:

1. Creates a temporary copy of the target repository.
2. Applies the generated `PatchDraft`.
3. Detects the project's test framework.
4. Executes the real test command using `subprocess`.
5. Captures exit code, stdout, stderr and execution time.
6. Deletes the temporary workspace.

Example:

```text
AI-generated Patch
       ↓
Temporary Repository
       ↓
Patch Applied
       ↓
pytest / npm test / cargo test / go test / mvn test
       ↓
PASS / FAIL
```

Docker sandboxing, network isolation and resource limits are planned future hardening improvements.

---

# Human-in-the-Loop by Design

AegisChain is designed to **assist security engineers, not silently replace them**.

```text
AI discovers
     ↓
AI reasons
     ↓
AI proposes patch
     ↓
Tests validate patch
     ↓
PR prepared
     ↓
       HUMAN
       APPROVES
     ↓
Commit / Release
```

A passing test does **not automatically authorize production deployment**.

---

# Why AegisChain Matters

AI-assisted software development is dramatically increasing the amount of code that can be produced. That creates a new bottleneck:

> **The problem is no longer only "Can AI write the code?" — it is "Can we continuously prove that the code is safe?"**

Traditional vulnerability scanners can produce thousands of findings, many of which may not be reachable or practically exploitable. AegisChain attempts to reduce this noise by connecting:

**Vulnerability → Reachability → Context → Risk → Remediation → Real Test Validation**

This creates a potential security workflow for the emerging **AI-generated software supply chain**, where organizations need automated verification without giving an AI unrestricted authority over production systems.

---

# Key Differentiator

### Traditional Scanner

```text
CVE detected
     ↓
Alert
     ↓
Security engineer investigates
```

### AegisChain

```text
CVE
 ↓
Is it reachable?
 ↓
What is the contextual risk?
 ↓
Can it be safely remediated?
 ↓
Generate patch
 ↓
Actually test patch
 ↓
Prepare PR
 ↓
Human approval
```

**Less triage noise. Evidence before action. Automation without blind autonomy.**

---

## Current Status & Honest Boundaries

AegisChain is a **hackathon prototype demonstrating the complete security workflow**, not a claim of production-grade autonomous security.

Current QA uses real subprocess-based test execution in an isolated temporary copy. Production hardening such as container sandboxing, stronger deterministic risk scoring, rate-limit handling, persistent audit infrastructure, and broader regression/security testing would be required before deployment at organizational scale.

---

## Tech Stack

```text
Python
FastAPI
LangGraph
LLMs / Gemini
GitHub API
Subprocess-based QA
REST API
React / Web Dashboard
```

### AegisChain

**Secure the code AI creates. Verify before humans ship it.**
