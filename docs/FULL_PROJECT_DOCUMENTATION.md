# ExitShield AI — Complete Project Documentation

**Hackathon:** HackWithHyderabad 4.0  
**Track:** Operations & Support — Compliance & Audit  
**Workspace:** `C:\ExitShieldAI`  
**Status:** `HACKATHON_MVP_READY` (`M00–M08` implemented; functional hackathon MVP on synthetic data — not an enterprise production platform)

---

## 1. Executive Summary & Core Innovation

Traditional employee offboarding relies on static HR/IT checklists (*disable corporate email, revoke VPN, collect laptop*). When post-exit audits uncover overlooked credentials—such as personal SSH deploy keys, unrotated staging webhooks, direct vendor portal logins outside SSO, or broken overnight pipelines whose service accounts were deleted before ownership transferred—those lessons rarely feed back into future exit workflows.

**ExitShield AI** solves this by combining deterministic dependency/continuity analysis with **Hindsight** persistent organizational memory (`Retain`, `Recall`, and `Reflect`):
- **Retain:** Stores human-verified post-audit failures and remediations (with automatic credential & PII scrubbing) inside an isolated Hindsight Cloud memory bank (`exitshield-ai-demo-bank`).
- **Recall:** Retrieves role-, department-, and resource-matched historical precedents for any departing employee while filtering out unrelated departmental noise.
- **Reflect:** Synthesizes grounded, conditional assurance guidance (*"verify when applicable"*) without asserting unverified credential ownership.

---

## 2. Complete Technology Stack (Verified Installed Versions)

### Runtime & Tooling
- **OS:** Windows x64
- **Python:** `3.12.10` (`.venv` virtual environment, `pip 26.3.1`)
- **Node.js & Package Manager:** Node.js `v26.15.1`, `npm.cmd` `11.21.3`
- **Git:** `2.56.1.windows.2`

### Backend Stack (`C:\ExitShieldAI\backend`)
| Technology | Installed Version | Role |
| :--- | :--- | :--- |
| **FastAPI** | `0.168.3` | REST API framework, lifespan hooks, OpenAPI contracts |
| **Uvicorn** | `0.58.0` | ASGI server running locally on `http://127.0.0.1:8001` |
| **Pydantic** | `2.14.4` | Strict request/response & experience schema validation |
| **Pydantic Settings** | `2.16.4` | `.env` configuration loader with `SecretStr` isolation |
| **SQLAlchemy** | `2.1.10` | SQLAlchemy 2.0 ORM managing local SQLite persistence |
| **SQLite** | Built-in | Transactional state (`data/exitshield.db`) |
| **Hindsight Client** | `1.3.2` (`hindsight-client==1.3.2`) | Official async SDK (`acreate_bank`, `aget_version`, `aretain`, `arecall`, `areflect`, `aclose`) targeting `https://api.hindsight.vectorize.io` (Provider API `1.3.0`) |
| **HTTPX** | `0.29.0` | Optional async Groq Chat Completions client & FastAPI `TestClient` |
| **Pytest** | `8.4.2` | Automated unit, integration, evaluation, and security tests |

### Frontend Stack (`C:\ExitShieldAI\frontend`)
| Technology | Installed Version | Role |
| :--- | :--- | :--- |
| **React** | `18.3.1` | Component-driven enterprise compliance UI |
| **TypeScript** | `5.7.3` | Strict static typing (`tsc -b --noEmit`) |
| **Vite** | `6.4.6` | Dev server (`http://localhost:5173`) & production bundler |
| **Tailwind CSS** | `4.3.5` (`@tailwindcss/vite`) | Dark-navy (`#091122`) & teal (`#14b8a6`) styling |
| **React Flow** | `@xyflow/react` `12.12.1` | Interactive access, continuity & memory precedent graph |
| **Lucide React** | `0.475.0` | Accessible UI iconography |
| **Vitest & React Testing Library** | `vitest` `3.2.7`, `@testing-library/react` `16.3.3`, `jsdom` `26.1.0` | Automated frontend component & workflow smoke tests |

### AI & Reasoning Architecture
- **Hindsight Cloud (Required, Live & Verified):** Persistent memory bank `exitshield-ai-demo-bank`.
- **Groq LLM (`llama-3.3-70b-versatile`, Optional):** Used via `GroqReasoningClient` only when `GROQ_API_KEY` is configured. When unconfigured, ExitShield AI executes cleanly and truthfully in `hindsight_live_grounded` mode using Hindsight's native `Recall` + `Reflect` synthesis and deterministic structural rules.

---

## 3. System Architecture & Repository Structure

```text
C:\ExitShieldAI
├── .env                        # Local secrets (Git-ignored)
├── .env.example                # Non-secret environment template
├── .gitignore                  # Excludes .env, .venv/, node_modules/, dist/, *.db, caches
├── README.md                   # Entry guide & quick start
├── backend/
│   ├── requirements.txt        # Pinned Python dependencies
│   ├── pyproject.toml          # Pytest configuration & live_hindsight marker
│   └── app/
│       ├── main.py             # FastAPI factory, lifespan SQLite init/seed, CORS, RequestIdMiddleware
│       ├── core/               # config.py, database.py, errors.py, logging.py
│       ├── memory/             # adapter.py, exceptions.py, sanitization.py
│       ├── models/             # offboarding.py (5 SQLAlchemy 2.0 ORM tables)
│       ├── schemas/            # error.py, health.py, memory.py, offboarding.py
│       ├── agents/             # risk_analyzer.py, checklist_agent.py, groq_client.py
│       ├── services/           # exit_service.py, seed_service.py, evaluation_service.py
│       └── api/                # health.py, memory.py, employees.py, exits.py, demo.py
├── frontend/
│   └── src/
│       ├── App.tsx             # Top-level navigation across M02-M05, M01 Memory Lab & M00 Health
│       ├── api/                # health.ts, memory.ts, offboarding.ts
│       ├── types/              # health.ts, memory.ts, offboarding.ts
│       └── components/         # OffboardingWorkspace.tsx, DependencyGraphView.tsx, MemoryLab.tsx
├── data/                       # Local SQLite database (ignored) & policy README
├── docs/                       # Architecture, Requirements, Hindsight Design, M01 Report, Eval, Pitch
└── scripts/                    # Startup & verification PowerShell/Python scripts
```

---

## 4. Complete Feature Matrix (`FR-01` – `FR-10` & `M00–M08`)

1. **Runtime Health & Telemetry (`M00`):** Live `GET /health` probing SQLite (`SELECT 1`), reporting honest provider readiness, correlation `X-Request-ID` headers, and standardized JSON error envelopes.
2. **Hindsight Persistent Memory Layer (`M01`, `FR-03`):** Dependency-injected `HindsightMemoryAdapter` supporting `check_status`, `ensure_bank`, `retain_experience`, `recall_experiences`, and `reflect_experiences` with explicit `asyncio.wait_for` timeouts, bounded retries (`429`/`5xx`/network), normalized provider errors, and `live` vs `mock` vs `unconfigured` mode transparency.
3. **Interactive Hindsight Memory Lab (`M01`, `M06`):** UI workbench for direct `Retain`, `Recall`, and `Reflect` operations, `EXIT-001` preset loading, case-reference badges, and a clearly labeled **2026-12-18 Verified Replay Fallback** when offline.
4. **Synthetic Employee & Application Ownership Registry (`M02`, `FR-01`):** Create/list synthetic employees (`*.example` emails enforced), attach applications/entitlements (`SSO`, `NON_SSO_CREDENTIAL`, `SSH_DEPLOY_KEY`, `SERVICE_PRINCIPAL`, `DIRECT_ADMIN`), track sole-owner flags and downstream business dependencies, and launch exit cases directly.
5. **Exit Case Lifecycle Management (`M02`, `FR-02`):** Create and track offboarding cases across `VOLUNTARY_RESIGNATION`, `URGENT_TERMINATION`, `CONTRACTOR_COMPLETION`, and `ROLE_TRANSFER`, transitioning cleanly through `OPEN` → `ASSESSED` → `IN_REVIEW` → `CLOSED`.
6. **Contextual Security & Continuity Risk Analysis (`M03`, `FR-04`):** Flags non-SSO credential surfaces, sole-owner service-principal continuity bottlenecks, and relevant historical Hindsight precedents, computing a non-probabilistic **Heuristic Risk Index (`0–100`)**.
7. **Interactive React Flow Dependency Graph (`M03`, `M06`, `FR-09`):** Visualizes Departing Employee → Applications/Entitlements → Downstream Impacts & Hindsight Precedents (`DependencyGraphView.tsx`) with click-to-inspect node details and relationship metadata.
8. **Adaptive Offboarding Agent & 3-Way Learning Comparison (`M04`, `M06`, `FR-05`, `FR-08`):**
   - Orders **`CONTINUITY_HANDOFF`** strictly before **`ACCESS_REVOCATION`** so critical pipelines/workflows transfer ownership before credentials are disabled.
   - Explicitly separates **1. Baseline Policy Controls**, **2. Current Resource & Continuity Controls**, and **3. Hindsight Memory-Derived Controls**—never misattributing asset-derived controls to Hindsight.
   - Filters out unrelated historical memories via word-boundary + role/department relevance matching (`evaluate_memory_relevance`).
9. **Human Verification, Feedback Learning Loop & Close Gate (`M05`, `FR-06`, `FR-07`):**
   - Per-item `VERIFIED` / `FLAGGED_GAP` / `WAIVED` status controls with reviewer name and audit notes.
   - Blocks premature closure (`409 UNVERIFIED_CRITICAL_CONTROLS`) while any `CRITICAL` or `HIGH` item remains unverified.
   - Retains verified reviewer discoveries (`verification_status="VERIFIED"`) directly into Hindsight Cloud (`exitshield-ai-demo-bank`) with duplicate retention guards and automatic secret scrubbing.
10. **Evidence-Based Exit Assurance Report (`M05`, `M06`, `FR-10`):** Computes `ASSURED` vs `ACTION_REQUIRED` status with verified/outstanding breakdown, memory citations, retained lessons, and downloadable **Markdown (`.md`)** and **JSON (`.json`)** exports.
11. **Controlled Evaluation Benchmark (`M07`):** `GET /api/demo/evaluation` and `scripts/run_m07_evaluation.py` run side-by-side Memory-Disabled vs. Memory-Enabled evaluations with injected cross-department noise (`EXIT-IRR-99`, Engineering `EXIT-001` on Finance).

---

## 5. End-to-End Operational Workflows

### Workflow A — Two-Case Persistent Organizational Learning Flow
1. **Seed State (`POST /api/demo/seed`):** Initializes `EMP-SYN-01` (Aarav Mehta, `CASE-001`, `URGENT_TERMINATION`), `EMP-SYN-02` (Maya Rao, `CASE-002`, `VOLUNTARY_RESIGNATION`), and `EMP-SYN-03` (Priya Nair, Finance Operations Analyst) in SQLite. Hindsight bank `exitshield-ai-demo-bank` holds historical precedent `EXIT-001` (*Software Engineer repository credentials*).
2. **Assess `CASE-001` (`POST /api/exits/{id}/assess`):**
   - **Memory-Disabled (`memory_enabled=false`):** Generates `4` static baseline controls.
   - **Memory-Enabled (`memory_enabled=true`):** Calls real Hindsight `Recall` & `Reflect`, recalling `EXIT-001`, detecting sole-owner `Nightly Billing ETL Pipeline` continuity handoff + non-SSO assets, and generating `9` ordered controls (`1` memory-derived).
3. **Human Verification & Retained Discovery (`PATCH .../checklist/{item_id}` + `POST .../feedback`):**
   - Reviewer verifies all `9/9` controls and submits a newly discovered verified risk (`EXIT-002` — *Staging Alerting Webhook* token outside SSO).
   - `submit_reviewer_feedback` enforces `VERIFIED`-only retention, scrubs secrets/PII, and calls live Hindsight `aretain` (`mode: live`), then closes `CASE-001` (`ASSURED`).
4. **Assess `CASE-002` Immediately Afterward (`POST /api/exits/{id}/assess`):**
   - Queries live Hindsight `Recall` & `Reflect` for Maya Rao; Hindsight immediately returns **both `EXIT-001` and `EXIT-002`**, generating `11` adaptive controls (`2` memory-derived, adding conditional Staging Alerting Webhook credential verification).
   - `GET /api/demo/two-case-summary` confirms `learning_verified: true`.

### Workflow B — Fresh Live Demo Lesson (Without Overwriting Prior Evidence)
1. In **Employees & Apps**, click **Initiate Exit Case** for `EMP-SYN-03` (Priya Nair, Finance) to open `CASE-003`.
2. In **Learning Feedback**, click **Generate Fresh Unique Lesson** (generates timestamped `EXIT-LIVE-<timestamp>`).
3. Submit verified feedback → Hindsight retains the fresh lesson without modifying `EXIT-001`/`EXIT-002`, ready to recall on the next Finance exit.

---

## 6. SQLite Data Model (`backend/app/models/offboarding.py`)

- **`employees` (`Employee`):** `id`, `employee_code` (unique), `full_name`, `email` (`*.example` unique), `role`, `department`, `clearance_tier`, `employment_type`, `manager_name`, `status`, `created_at` → 1:N `assets`, 1:N `exit_cases`.
- **`system_assets` (`SystemAsset`):** `id`, `employee_id` (FK), `system_name`, `category`, `auth_type`, `access_level`, `is_sole_owner`, `continuity_criticality`, `downstream_dependency`, `notes`.
- **`exit_cases` (`ExitCase`):** `id`, `case_code` (unique), `employee_id` (FK), `exit_type`, `target_exit_date`, `status`, `initiated_by`, `notes`, `risk_score`, `risk_level`, `reasoning_mode`, `memory_enabled_summary`, `recalled_case_refs_json`, `recalled_memories_json`, `risk_findings_json`, `baseline_checklist_json`, `comparison_summary_json`, `assessed_at`, timestamps → 1:N `checklist_items`, 1:N `feedback_entries`.
- **`checklist_items` (`ChecklistItem`):** `id`, `exit_case_id` (FK), `step_order`, `phase`, `title`, `description`, `priority`, `source`, `affected_resource`, `cited_case_ids_json`, `evidence_note`, `verification_status`, `reviewer_name`, `reviewer_notes`, `verified_at`.
- **`reviewer_feedback` (`ReviewerFeedback`):** `id`, `exit_case_id` (FK), `lesson_case_id`, `affected_resource`, `failure_description`, `root_cause`, `corrective_action`, `verified_outcome`, `verification_status`, `reviewer_name`, `retained_in_hindsight`, `hindsight_document_id`, `hindsight_execution_mode`, `created_at`.

---

## 7. Complete REST API Reference (`http://127.0.0.1:8001`)

| Group | Method & Path | Purpose |
| :--- | :--- | :--- |
| **System** | `GET /health` | Service status, SQLite `SELECT 1` probe, Hindsight & Groq configuration gates |
| **Memory (`M01`)** | `GET /api/memory/status` | Live Hindsight bank reachability, SDK & API versions |
| | `POST /api/memory/retain` | Sanitize & retain `VERIFIED` experience (with duplicate fingerprint guard) |
| | `POST /api/memory/recall` | TEMPR precedent retrieval with extracted `case_references` |
| | `POST /api/memory/reflect` | Grounded reflection synthesis with conditional recommendation guardrails |
| **Employees (`M02`)** | `GET /api/employees` | List synthetic employees and assigned applications |
| | `POST /api/employees` | Create synthetic employee (`*.example` email enforced) with initial assets |
| | `GET /api/employees/{id}` | Retrieve single employee & asset inventory |
| | `POST /api/employees/{id}/assets` | Attach application/entitlement/continuity dependency |
| **Exit Cases (`M02–M05`)** | `GET /api/exits` | List exit cases with summary risk & verification counts |
| | `POST /api/exits` | Initiate new exit case for a synthetic employee |
| | `GET /api/exits/{id}` | Full case detail, checklist, baseline diff, findings, feedback & graph |
| | `GET /api/exits/{id}/graph` | React Flow nodes & edges payload |
| | `POST /api/exits/{id}/assess` | Run M03–M04 risk analysis & checklist generation (`memory_enabled: true/false`) |
| | `PATCH /api/exits/{id}/checklist/{item_id}` | Reviewer verification (`VERIFIED`, `FLAGGED_GAP`, `WAIVED`, `PENDING`) |
| | `POST /api/exits/{id}/feedback` | Retain verified discovery into Hindsight (`409` on duplicate, `422` if unverified) |
| | `POST /api/exits/{id}/close` | Sign off & close case (`409` if `CRITICAL`/`HIGH` controls unresolved) |
| | `GET /api/exits/{id}/report` | Evidence-based Exit Assurance Report JSON + Markdown |
| **Demo & Eval (`M07`)** | `POST /api/demo/seed` | Seed synthetic demo dataset if empty (dev/test only) |
| | `POST /api/demo/reset` | Reset local SQLite `CASE-001` & `CASE-002` to `OPEN` (`403` in prod; preserves Hindsight) |
| | `GET /api/demo/two-case-summary` | Compare `CASE-001` vs. `CASE-002` memory learning delta |
| | `GET /api/demo/evaluation` | Controlled M07 benchmark (Memory-Disabled vs. Enabled + noise filtering) |

---

## 8. Security, Privacy & Verification Summary

- **Secret & PII Isolation:** `.env` excluded via `.gitignore`; keys loaded only server-side as `SecretStr`; `CredentialRedactionFilter` scrubs logs; `sanitize_memory_text()` strips PEM private keys, GitHub/Groq/Slack/AWS tokens, `Bearer` tokens, passwords, and non-synthetic emails before Hindsight ingestion.
- **Verified Automated Counts:** `25 passed` backend non-live tests + `1 passed` live cross-process persistence test (`tests/test_memory_live.py`, 20.01s) + `6 passed` frontend Vitest tests + clean `tsc -b --noEmit` & `vite build` + live `learning_verified: true` two-case run on Hindsight Cloud (`API 1.3.0`).
- **Startup Scripts:** `scripts/start_exitshield.ps1` launches backend (`http://127.0.0.1:8001`) and frontend (`http://localhost:5173`).
- **Known Limitations & Pending Team Items:** `GROQ_API_KEY` is optional/unconfigured (`hindsight_live_grounded` active); all integrations are simulated (`*.example` only); team still completes Git commit/push, Band AI Desktop usage, video recording, and live pitch.

