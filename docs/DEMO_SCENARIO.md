# ExitShield AI — Synthetic Two-Case Offboarding Learning Demo

## 1. Synthetic Data Policy

All demo profiles, emails (`*.example`), system footprints, and offboarding discoveries are **100% synthetic**. Employee creation enforces synthetic domains, and `sanitize_memory_text()` redacts credentials or non-synthetic emails before Hindsight retention.

---

## 2. Live Two-Case Learning Demonstration (Verified Against Hindsight Cloud)

### Setup
- **Bank ID:** `exitshield-ai-demo-bank` (pre-seeded with verified historical case **`EXIT-001`** from `M01`: *Software Engineer departed without verifying separately configured Source code repository credentials*).
- **SQLite Seed Cases:**
  1. **`CASE-001` — Aarav Mehta (Synthetic):** `Software Engineer`, `Engineering`, `URGENT_TERMINATION`, owns `Source code repository` (`SSH_DEPLOY_KEY`), `Nightly Billing ETL Pipeline (Airflow DAG)` (`SERVICE_PRINCIPAL`, `is_sole_owner=True`, `CRITICAL`), and `Staging Alerting Webhook` (`NON_SSO_CREDENTIAL`).
  2. **`CASE-002` — Maya Rao (Synthetic):** `Software Engineer`, `Engineering`, `VOLUNTARY_RESIGNATION`, owns `Source code repository`, `Staging Alerting Webhook`, and `Terraform Cloud Workspace`.

### Observed Live Flow (`2026-12-18`)

1. **Assess `CASE-001` (Memory-Enabled vs. Memory-Disabled):**
   - **Memory-Disabled Baseline:** Generates 4 generic controls (Email SSO, VPN, Endpoint return, HR sign-off) — missing the Airflow DAG continuity bottleneck and repository/webhook credentials.
   - **Memory-Enabled Run:** Calls live Hindsight `Recall` & `Reflect`, recalling **`EXIT-001`** and generating **9 ordered controls** (continuity handoff first, non-SSO asset checks, `[EXIT-001]` memory control, and baseline revocation).
2. **Verify `CASE-001` & Retain New Discovery (`EXIT-002`):**
   - Reviewer verifies all 9 controls on `CASE-001` and logs a newly discovered residual risk: **`EXIT-002`** (*Staging Alerting Webhook incoming token and personal developer tunnel config stayed active outside central SSO*).
   - `POST /api/exits/{id}/feedback` calls live Hindsight `Retain` (`retained_in_hindsight: true`, `mode: live`) and closes `CASE-001` (`CLOSED`, Assurance Report `ASSURED`, `9/9` verified).
3. **Assess `CASE-002` Immediately Afterward:**
   - `POST /api/exits/{id}/assess` queries live Hindsight `Recall` & `Reflect` for `Maya Rao`.
   - Hindsight immediately recalls **both `EXIT-001` and `EXIT-002`**, increasing adaptive controls to **11** (including the newly learned `[EXIT-002] Verify separately configured Staging Alerting Webhook credentials (when applicable)`).
   - `GET /api/demo/two-case-summary` reports `learning_verified: true`.

---

## 3. Resetting for Repeated Live Presentations

Use **Reset Two-Case Demo** in the UI (or `POST /api/demo/reset`) to reset local SQLite assessment state for `CASE-001` and `CASE-002` back to `OPEN` while preserving organizational memory in `exitshield-ai-demo-bank` (or submit a fresh timestamped `lesson_case_id` in the Learning Feedback tab to show live retention on demand).
