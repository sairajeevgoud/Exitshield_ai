# ExitShield AI — M07 Evidence-Based Evaluation Results

**Date:** `2026-12-18`  
**Evaluation Harness:** `backend/app/services/evaluation_service.py` (`GET /api/demo/evaluation`, `scripts/run_m07_evaluation.py`) & `backend/tests/test_m07_evaluation_and_security.py`

> **Reporting Principle:** Every figure below reflects directly observed controlled-evaluation output or directly observed live Hindsight Cloud runs. ExitShield AI makes **zero fabricated business-impact, accuracy, or risk-reduction percentage claims**.

---

## 1. Controlled Evaluation Methodology (`Memory-Disabled` vs. `Memory-Enabled`)

To measure the genuine contribution of Hindsight memory independently of static rules or asset-continuity checks, the controlled evaluation holds the departing employee profile, assigned systems, and baseline policy constant while toggling `memory_enabled`, and injects **irrelevant historical memories** to test false-positive resistance.

### Three-Way Control Attribution
Adaptive offboarding controls are explicitly separated into:
1. **Baseline Policy Controls:** Static SSO, email, VPN, physical device, and HR sign-off (`4` items).
2. **Current Resource & Continuity Analysis:** Deterministic controls derived solely from current non-SSO assets and sole-owner dependencies (*never attributed to Hindsight*).
3. **Hindsight Memory-Derived Controls:** Controls backed strictly by relevant recalled historical precedents (`EXIT-*`), after filtering out unrelated departmental records.

---

## 2. Observed Controlled Evaluation Measurements (`scripts/run_m07_evaluation.py`)

### Scenario `EVAL-01`: `Software Engineer` (`Engineering`)
- **Injected Relevant Cases:** `EXIT-001` (Git repository SSH/credentials), `EXIT-002` (Staging Alerting Webhook)
- **Injected Irrelevant Noise:** `EXIT-IRR-99` (`Marketing Coordinator`, `Social Media Scheduler`, Instagram password)

| Metric | Memory Disabled | Memory Enabled |
| :--- | :--- | :--- |
| Total Controls | `4` | `11` |
| Baseline Policy Controls | `4` | `4` |
| Current Resource & Continuity Controls | `0` *(baseline template only)* | `5` |
| **Hindsight Memory-Derived Controls** | `0` | **`2`** |
| **Irrelevant Memories Filtered** | `0` | **`1`** (`EXIT-IRR-99` excluded) |
| **Relevant Control Coverage** | `1 / 4` (`25%`) | **`4 / 4` (`100%`)** |
| Missed Expected Controls | `source code repository`, `staging alerting webhook`, `nightly billing etl pipeline` | **None** |
| Historical Reference Accuracy | `0.0` | **`1.0`** (`EXIT-001`, `EXIT-002`) |
| Unnecessary / False-Positive Recommendations | `0` | **`0`** |
| Execution Latency (in-memory harness) | `1 ms` | `2 ms` |

### Scenario `EVAL-02`: `Finance Operations Analyst` (`Finance`) — Negative Cross-Department Noise Control
- **Injected Relevant Case:** `EXIT-FIN-10` (`External Vendor Procurement Portal` direct admin)
- **Injected Irrelevant Noise:** `EXIT-001` (`Software Engineer`, `Source code repository`)

| Metric | Memory Disabled | Memory Enabled |
| :--- | :--- | :--- |
| Total Controls | `4` | `7` |
| Baseline Policy Controls | `4` | `4` |
| Current Resource & Continuity Controls | `0` | `2` |
| **Hindsight Memory-Derived Controls** | `0` | **`1`** |
| **Irrelevant Memories Filtered** | `0` | **`1`** (`EXIT-001` excluded) |
| **Relevant Control Coverage** | `1 / 2` (`50%`) | **`2 / 2` (`100%`)** |
| Missed Expected Controls | `external vendor procurement portal` | **None** |
| Historical Reference Accuracy | `0.0` | **`1.0`** (`EXIT-FIN-10`) |
| Unnecessary / False-Positive Recommendations | `0` | **`0`** |
| Execution Latency (in-memory harness) | `1 ms` | `1 ms` |

---

## 3. Observed Live Hindsight Cloud Two-Case Execution (`2026-12-18`)

Executed against live Hindsight Cloud (`https://api.hindsight.vectorize.io`, API `1.3.0`, Bank `exitshield-ai-demo-bank`) in `hindsight_live_grounded` mode (total end-to-end 2-case script duration including SQLite writes, checklist verification, live Retain, and 2 live Recall+Reflect runs: `36s`):

- **`CASE-001` (`Aarav Mehta`, `URGENT_TERMINATION`):**
  - Baseline: `4` controls
  - Memory-Enabled Adaptive: `9` controls (`1` memory-derived from **`EXIT-001`**)
  - Verified `9/9`, retained **`EXIT-002`** (*Staging Alerting Webhook*), closed `CASE-001` (`ASSURED`).
- **`CASE-002` (`Maya Rao`, `VOLUNTARY_RESIGNATION`):**
  - Baseline: `4` controls
  - Memory-Enabled Adaptive: `11` controls (`2` memory-derived from **`EXIT-001`, `EXIT-002`**)
  - `GET /api/demo/two-case-summary` returned `learning_verified: true`.

---

## 4. Heuristic Risk Index Calibration Review

During M05 testing, both `CASE-001` and `CASE-002` reached `100/100`, compressing discrimination. In M07 (`backend/app/agents/risk_analyzer.py`), the scoring formula was recalibrated with bounded sub-scores (`base=10`, `exit_urgency<=20`, `non_sso_surface<=24`, `continuity<=24`, `relevant_memory<=15`) and explicitly labeled **`Heuristic Index (0-100, non-probabilistic)`** in both API schemas and UI:

- Verified test separation (`test_heuristic_risk_index_discriminates_between_low_high_and_critical_cases`):
  - Standard SSO-only voluntary exit (`CASE-LOW-01`): **`LOW` (`< 28`)**
  - Voluntary exit with non-SSO assets + `HIGH` continuity (`CASE-002`): **`HIGH`**
  - Urgent termination with non-SSO assets + `CRITICAL` sole-owner ETL (`CASE-001`): **`CRITICAL` (`< 100`)**
  - Strict ordering verified: `LOW < CASE-002 < CASE-001 < 100`.

