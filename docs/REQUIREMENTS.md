# ExitShield AI — Requirements & Implementation Matrix

## 1. Hackathon Context & Mandatory Deliverables

- **Event:** HackWithHyderabad 4.0
- **Track:** Operations & Support — Compliance & Audit
- **Product Positioning:** Functional hackathon MVP demonstrating persistent organizational memory for employee offboarding assurance.

### Mandatory Hackathon Requirements

| ID | Mandatory Requirement | Target Milestone | Current Status |
| :--- | :--- | :--- | :--- |
| **HR-01** | Actual Hindsight Cloud memory integration | M01 | **Complete** (`hindsight-client==1.3.2`, live bank `exitshield-ai-demo-bank`, API `1.3.0`) |
| **HR-02** | Demonstrate `Retain`, `Recall`, and `Reflect` operations | M01, M04, M05 | **Complete** (verified live in M01 `EXIT-001` & M05 two-case learning demo) |
| **HR-03** | Demonstrate measurable improvement from historical experience | M05, M06, M07 | **Complete (`M05`)** (`CASE-001` retained `EXIT-002`, `CASE-002` recalled `EXIT-001, EXIT-002`) |
| **HR-04** | Clean, documented Git repository with secret protections | M00–M08 | Secret protections & docs verified (`M00–M05`) |
| **HR-05** | Working live web application | M00–M06 | Live full-stack app running (`127.0.0.1:8001` + `localhost:5173`) |
| **HR-06** | Demo video and clear explanation of memory usage | M08 | Planned |
| **HR-07** | Mandatory participant use of Band AI Desktop | M08 / Team Workflow | Tracked in submission checklist |
| **HR-08** | Content deliverables for all team members | M08 | Planned |

---

## 2. Functional Requirements (`FR-01` – `FR-10`)

| Req ID | Requirement | Target Milestone | Status (`M05`) |
| :--- | :--- | :--- | :--- |
| **FR-01** | **Employee profile management:** Create/list synthetic employees (`*.example` emails) with role, department, clearance tier, and system/dependency assets. | M02 | **Implemented** (`/api/employees`, UI registry & creation form) |
| **FR-02** | **Employee exit case creation:** Initiate structured offboarding cases (`VOLUNTARY_RESIGNATION`, `URGENT_TERMINATION`, `CONTRACTOR_COMPLETION`, `ROLE_TRANSFER`). | M02 | **Implemented** (`/api/exits`, UI case list & creation form) |
| **FR-03** | **Hindsight Retain, Recall and Reflect integration:** Live SDK/API wrapper targeting an isolated Hindsight Cloud `bank_id`. | M01 | **Complete** (`HindsightMemoryAdapter`, `/api/memory/*`, live bank verified) |
| **FR-04** | **Contextual security & business continuity risk analysis:** Combine employee system footprint with recalled historical failures. | M03 | **Implemented** (`risk_analyzer.py`, `/api/exits/{id}/assess`) |
| **FR-05** | **Adaptive offboarding checklist:** Generate tailored, evidence-cited offboarding checklists ordered continuity-before-revocation. | M04 | **Implemented** (`checklist_agent.py`, `hindsight_memory` + `dependency_continuity` + `baseline`) |
| **FR-06** | **Human verification and feedback:** Verify checklist items (`VERIFIED`, `FLAGGED_GAP`, `WAIVED`), block premature close on unverified critical controls, and submit audit notes. | M05 | **Implemented** (`PATCH /api/exits/{id}/checklist/{item_id}`, `POST /api/exits/{id}/close`) |
| **FR-07** | **Persistent learning from verified outcomes:** Retain verified reviewer discoveries back into Hindsight so subsequent exit cases inherit the lesson. | M05 | **Implemented & Live-Verified** (`POST /api/exits/{id}/feedback` → `EXIT-002` recalled in `CASE-002`) |
| **FR-08** | **Memory-enabled vs. memory-disabled comparison:** Run side-by-side baseline vs. Hindsight-augmented assurance runs to prove delta. | M04, M06 | **Implemented** (`memory_enabled: true/false`, `ComparisonSummary` & side-by-side UI) |
| **FR-09** | **Interactive employee access & dependency visualization:** Render employee-to-system/continuity/memory precedent graph with React Flow. | M03, M06 | **Implemented** (`DependencyGraphView.tsx` using `@xyflow/react`) |
| **FR-10** | **Evidence-based exit assurance report:** Structured compliance report citing verified revocations, memory precedents, retained lessons, and Markdown export. | M05, M06 | **Implemented** (`GET /api/exits/{id}/report` + Assurance Report tab) |

---

## 3. Non-Functional & Security Safeguards

- **NFR-01 (Runtime & AI Transparency):** `GET /health`, `GET /api/memory/status`, and `reasoning_mode` report exact live vs. mock vs. optional Groq fallback status truthfully without fabricating provider calls.
- **NFR-02 (Consistent Error Contract):** Centralized JSON exception handlers returning `{ "error": { "code", "message", "request_id", "details?" } }`.
- **NFR-03 (Credential & Secret Protection):** `.env` excluded via `.gitignore`, `SecretStr` configuration, `CredentialRedactionFilter`, and pre-retention `sanitize_memory_text()`.
- **NFR-04 (Strictly Synthetic Data Enforcement):** Employee creation validates `@*.example` / `example.com/org/net` email domains and `sanitize_memory_text()` redacts non-synthetic emails/tokens.
