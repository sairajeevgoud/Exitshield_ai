# ExitShield AI

**Memory-Powered Employee Offboarding Assurance Agent**  
*HackWithHyderabad 4.0 — Operations & Support (Compliance & Audit)*

ExitShield AI helps security, IT operations, and compliance teams eliminate recurring blind spots during employee offboarding. Instead of relying on static HR checklists that repeat past mistakes, ExitShield AI pairs deterministic dependency analysis with **Hindsight** persistent organizational memory (**Retain**, **Recall**, and **Reflect**) so every human-verified post-exit discovery strengthens future offboarding plans.

> **Hackathon Scope Notice:** ExitShield AI is a functional hackathon MVP built exclusively on synthetic organizational profiles (`*.example`). It performs simulated compliance assurance and makes no real account revocations or enterprise production-readiness claims.

---

## Milestone Status (`M00–M08` Implemented)

| Milestone | Deliverable | Status |
| :--- | :--- | :--- |
| **M00** | Project foundation, FastAPI + SQLite, `/health`, React/Vite/Tailwind UI, Git hygiene | **COMPLETE** |
| **M01** | Official `hindsight-client==1.3.2` adapter, `/api/memory/*`, live cross-process persistence (`EXIT-001`) | **COMPLETE** |
| **M02** | Synthetic employee registry (`*.example`), system ownership & exit case lifecycle | **COMPLETE** |
| **M03** | Security & continuity risk analyzer + interactive React Flow dependency graph | **COMPLETE** |
| **M04** | Adaptive offboarding agent (real Hindsight `Recall`/`Reflect` + optional Groq) & 3-way comparison | **COMPLETE** |
| **M05** | Checklist verification, verified-only Hindsight learning retention (`EXIT-002`), close gate & assurance report | **COMPLETE** |
| **M06** | Enterprise dashboard metrics, Employee Workspace, Graph Node Inspector, JSON/Markdown exports & replay fallback | **COMPLETE** |
| **M07** | Controlled evaluation benchmark, irrelevant-memory filtering (`0` false positives), heuristic risk calibration & security audit | **COMPLETE** |
| **M08** | Final docs, judge pitch, narration script, content drafts, submission checklist & Windows startup scripts | **COMPLETE** *(Team action items tracked below)* |

---

## Windows Startup & Verification

> **Port Note:** Port `8000` is occupied on this workstation by an existing system service (`splunkd`). ExitShield AI runs its backend on **`http://127.0.0.1:8001`** and frontend on **`http://localhost:5173`**.

### One-Command Launch (Windows PowerShell)

```powershell
C:\ExitShieldAI\scripts\start_exitshield.ps1
```

Or launch separately:

```powershell
# Terminal 1 — FastAPI Backend (http://127.0.0.1:8001)
C:\ExitShieldAI\scripts\start_backend.ps1

# Terminal 2 — React + Vite Frontend (http://localhost:5173)
C:\ExitShieldAI\scripts\start_frontend.ps1
```

### Verification Commands

```powershell
# Backend regression tests (25 unit/API/evaluation/security tests; excludes billable live calls)
Set-Location C:\ExitShieldAI\backend
C:\ExitShieldAI\.venv\Scripts\python.exe -m pytest -m "not live_hindsight" -v -rs

# Controlled M07 benchmark report
Set-Location C:\ExitShieldAI
C:\ExitShieldAI\.venv\Scripts\python.exe scripts\run_m07_evaluation.py

# Frontend TypeScript check, Vitest tests & production build
Set-Location C:\ExitShieldAI\frontend
npm.cmd run typecheck
npm.cmd run test
npm.cmd run build
```

---

## Documentation & Submission Pack

- [docs/REQUIREMENTS.md](docs/REQUIREMENTS.md) — Functional requirements (`FR-01`–`FR-10`) & hackathon criteria
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — System architecture & Node.js `v26.15.1` verification
- [docs/HINDSIGHT_DESIGN.md](docs/HINDSIGHT_DESIGN.md) — Official `hindsight-client==1.3.2` Retain/Recall/Reflect architecture
- [docs/M01_VERIFICATION_REPORT.md](docs/M01_VERIFICATION_REPORT.md) — Live Hindsight Cloud & cross-process persistence evidence
- [docs/EVALUATION_RESULTS.md](docs/EVALUATION_RESULTS.md) — Controlled M07 benchmark & heuristic risk index analysis
- [docs/FINAL_VERIFICATION_REPORT.md](docs/FINAL_VERIFICATION_REPORT.md) — `M00–M08` final readiness & security verification
- [docs/DEMO_SCRIPT_AND_PITCH.md](docs/DEMO_SCRIPT_AND_PITCH.md) — 2–3 minute judge pitch, live walkthrough & video narration script
- [docs/SUBMISSION_AND_CONTENT_PACK.md](docs/SUBMISSION_AND_CONTENT_PACK.md) — GitHub checklist, team pending tasks, draft article & social media post
- [docs/DEVELOPMENT_LOG.md](docs/DEVELOPMENT_LOG.md) — Engineering milestone log (`M00–M08`)
