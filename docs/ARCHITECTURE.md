# ExitShield AI — System Architecture (`M00–M05`)

## 1. Architectural Overview

ExitShield AI separates **deterministic transactional workflow state** (SQLite via SQLAlchemy `2.1.10`) from **persistent organizational memory** (Hindsight Cloud via `hindsight-client==1.3.2`).

```mermaid
flowchart LR
    UI["React + Vite + Tailwind + React Flow UI<br/>Offboarding Workspace & Memory Lab<br/>(http://localhost:5173)"]
    API["FastAPI Backend<br/>/health, /api/memory/*, /api/employees, /api/exits, /api/demo<br/>(http://127.0.0.1:8001)"]
    AGENTS["Risk Analyzer & Adaptive Checklist Agent<br/>(Dependency Continuity + Hindsight + Optional Groq)"]
    ADAPT["HindsightMemoryAdapter<br/>DI + Sanitizer + Retry/Timeout"]
    DB[("SQLite via SQLAlchemy 2.x<br/>data/exitshield.db")]
    HS["Hindsight Cloud API<br/>(api.hindsight.vectorize.io • API v1.3.0)<br/>acreate_bank / aretain / arecall / areflect"]
    GQ["Groq LLM API<br/>(Optional when GROQ_API_KEY set)"]

    UI -->|"JSON over HTTP (CORS)"| API
    API -->|"Employees, Assets, Exit Cases, Checklists, Feedback"| DB
    API --> AGENTS
    AGENTS --> ADAPT
    ADAPT -->|"Bearer Auth (Server-Only)"| HS
    AGENTS -.->|"Optional Synthesis when Configured"| GQ
```

> **Local Port Resolution:** On the Windows development host, TCP port `8000` is bound by an existing system service (`splunkd`, PID `4680`). ExitShield AI binds FastAPI cleanly on `http://127.0.0.1:8001` (overridable via `VITE_API_BASE_URL`).

---

## 2. Backend Module Boundaries (`backend/app/`)

| Module | Implemented Responsibilities (`M00–M05`) |
| :--- | :--- |
| `app/main.py` | FastAPI factory (`create_app`), SQLite `create_all`, idempotent synthetic demo seeding in non-test mode, CORS, `RequestIdMiddleware` |
| `app/core/` | `Settings` (`pydantic-settings`), SQLite engine/session factory, `CredentialRedactionFilter`, unified JSON error envelopes |
| `app/memory/` | `HindsightMemoryAdapter`, `HindsightAsyncClientProtocol` DI, `sanitize_memory_text()`, normalized provider errors |
| `app/models/offboarding.py` | ORM entities: `Employee`, `SystemAsset`, `ExitCase`, `ChecklistItem`, `ReviewerFeedback` |
| `app/agents/risk_analyzer.py` | Contextual non-SSO + sole-owner continuity + historical memory risk scorer & React Flow node/edge graph builder |
| `app/agents/checklist_agent.py` | Generates Memory-Disabled static baseline vs. Memory-Enabled adaptive checklist (`CONTINUITY_HANDOFF` → `CREDENTIAL_VERIFICATION` → `ACCESS_REVOCATION` → `FINAL_AUDIT`) |
| `app/agents/groq_client.py` | Optional `httpx` Groq Chat Completions client; never fakes Groq output when `GROQ_API_KEY` is unconfigured |
| `app/services/` | `exit_service.py` (CRUD, assessment, item verification, feedback retention, close gate, assurance report, two-case delta) & `seed_service.py` |
| `app/api/` | `health.py`, `memory.py`, `employees.py`, `exits.py`, `demo.py` |

---

## 3. Frontend Architecture (`frontend/src/`)

- **Unified Workspace Shell (`App.tsx`):** Responsive dark-navy/teal interface switching seamlessly between **Offboarding Assurance (`M02–M05`)**, **Hindsight Memory Lab (`M01`)**, and **Runtime & Architecture (`M00`)**.
- **Offboarding Workbench (`components/OffboardingWorkspace.tsx`):**
  - **Two-Case Learning Tracker:** Live comparison strip tracking `CASE-001`, retained feedback lessons (`EXIT-002`), and `CASE-002` recall improvement.
  - **Employee & Case Management (`M02`):** Synthetic employee/asset directory and case creation forms.
  - **Checklist & Compare Tab (`M04`–`M05`):** Side-by-side Memory-Disabled baseline vs. Memory-Enabled adaptive controls, Hindsight Reflect synthesis, reviewer verification (`Verify`, `Flag Gap`, `Waive`), and `Close & Sign Off` gate.
  - **Interactive React Flow Graph (`components/DependencyGraphView.tsx`, `M03`):** Visualizes Employee → System Assets (SSO vs. Non-SSO / Sole Owner) → Downstream Continuity Impacts & Hindsight Memory Precedents.
  - **Learning Feedback & Assurance Report Tabs (`M05`):** Submits verified post-audit discoveries directly into Hindsight Cloud (`POST /api/exits/{id}/feedback`) and renders exportable Markdown compliance assurance reports (`GET /api/exits/{id}/report`).

---

## 4. Node.js `v26.15.1` Compatibility Record

All direct frontend dependencies (`react@18.3.1`, `vite@6.4.6`, `tailwindcss@4.3.5`, `@xyflow/react@12.12.1`, `lucide-react@0.475.0`, `vitest@3.2.7`, `typescript@5.7.3`) pass `tsc -b --noEmit`, `vitest run` (6/6 tests across 3 suites), and `vite build` cleanly on Node.js `v26.15.1` (`npm.cmd` `11.21.3`).
