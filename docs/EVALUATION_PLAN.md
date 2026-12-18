# ExitShield AI — Testing & Evaluation Plan

## 1. Automated Verification Strategy by Layer

| Layer | Toolchain | `M00` Coverage (Implemented) | `M01–M07` Planned Coverage |
| :--- | :--- | :--- | :--- |
| **Backend Unit & API** | `pytest`, `httpx` / FastAPI `TestClient` | `GET /health` 200 contract, SQLite probe, CORS preflight (`localhost:5173`), 404/409/500 error envelopes, `X-Request-ID` propagation, credential log redaction | Hindsight adapter contract tests, employee/exit CRUD, risk scoring, checklist schema validation, feedback retention |
| **Frontend Component & Smoke** | `vitest`, `@testing-library/react`, `@testing-library/user-event`, `jsdom` | Product branding, loading state, connected health telemetry rendering, offline error alert + manual retry recovery | Exit case creation form, React Flow graph rendering, checklist verification workflow, memory-on/off diff view |
| **Static Type & Build Integrity** | `tsc -b`, `vite build`, `pip check` | Strict TypeScript compilation, production bundle build, Python dependency graph consistency | Continuous enforcement at every milestone gate |
| **Live Integration Check** | Uvicorn (`127.0.0.1:8000`) + Vite (`localhost:5173`) | Live HTTP health probe + cross-origin frontend-to-backend fetch verification | End-to-end Retain → Recall → Reflect learning loop verification |

---

## 2. Memory Effectiveness Evaluation Protocol (`M07`)

To rigorously validate ExitShield AI's core differentiator (25% Hindsight Memory + 30% Innovation judging weight), `M07` will execute a repeatable benchmark across synthetic exit cases:

### 2.1 Evaluation Dimensions

1. **Historical Blind-Spot Recall Rate:**
   - Percentage of seeded non-SSO / operational continuity risks surfaced when assessing a matching role and system profile in **Memory-Enabled** mode vs. **Memory-Disabled** mode.
2. **Single-Shot Post-Feedback Adaptation (`Retain` → `Recall`/`Reflect`):**
   - Verify that after retaining 1 verified human reviewer finding on Exit Case $N$, Exit Case $N+1$ (sharing overlapping role or system dependencies) incorporates a corresponding preventive checklist control with explicit precedent citation.
3. **Citation Faithfulness:**
   - Every memory-attributed checklist item must reference an actual recalled Hindsight memory entry or reflection insight rather than hallucinated history.
4. **Continuity vs. Security Sequencing:**
   - Evaluate whether `Reflect` properly orders business-continuity handoffs (e.g., transferring scheduled job ownership) ahead of destructive credential disablement.

---

## 3. Milestone Gate Policy

Every milestone (`M00` through `M08`) requires:
- Zero broken Python or npm dependencies (`pip check`, `npm.cmd run build`).
- 100% passing automated backend (`pytest`) and frontend (`vitest`) test suites.
- No secret leakage in tracked files, logs, or frontend bundles (`git status` audit).
- Truthful documentation distinguishing implemented features from planned milestones.

