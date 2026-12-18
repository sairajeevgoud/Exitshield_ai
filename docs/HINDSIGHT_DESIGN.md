# ExitShield AI — Hindsight Persistent Memory Design (`M01` Implementation)

## 1. Official SDK & Provider Configuration

ExitShield AI integrates with Hindsight using the official Python SDK **`hindsight-client==1.3.2`** (`Hindsight` class from `hindsight_client`).

| Environment Variable | Validated Requirement | Default / Format |
| :--- | :--- | :--- |
| `HINDSIGHT_API_URL` | Base HTTP(S) URL of Hindsight Cloud or self-hosted Hindsight API | `https://api.hindsight.vectorize.io` |
| `HINDSIGHT_API_KEY` | Bearer authentication token (`SecretStr`, server-only) | Configured in local `.env` (never committed) |
| `HINDSIGHT_BANK_ID` | Dedicated memory bank isolating ExitShield AI demonstration data | `exitshield-ai-demo-bank` |
| `HINDSIGHT_TIMEOUT_SECONDS` | Per-operation async timeout enforced by adapter (`0 < t <= 300`) | `30.0` |

### Why Async SDK Methods Are Mandatory in FastAPI

In `hindsight-client==1.3.2`, synchronous methods (`retain`, `recall`, `reflect`, `create_bank`) invoke `asyncio.run_until_complete` internally and raise errors inside a running event loop. `HindsightMemoryAdapter` exclusively invokes the official asynchronous counterparts:
- `await client.acreate_bank(bank_id, retain_mission=..., reflect_mission=...)`
- `await client.aget_version()`
- `await client.aretain(bank_id, content, timestamp=..., context=..., document_id=..., metadata=..., tags=...)`
- `await client.arecall(bank_id, query, budget=...)`
- `await client.areflect(bank_id, query, budget=..., context=..., include_facts=True)`
- `await client.aclose()`

---

## 2. Memory Adapter Architecture (`backend/app/memory/`)

```mermaid
sequenceDiagram
    participant UI as Frontend Memory Lab
    participant API as FastAPI /api/memory/*
    participant SAN as sanitize_memory_text()
    participant ADP as HindsightMemoryAdapter
    participant HS as Hindsight Cloud (hindsight-client 1.3.2)

    UI->>API: POST /api/memory/retain (OffboardingExperience)
    API->>ADP: retain_experience(payload)
    ADP->>ADP: Enforce verification_status == "VERIFIED"
    ADP->>SAN: Scrub tokens, private keys, passwords & non-synthetic emails
    ADP->>HS: acreate_bank(bank_id, retain_mission, reflect_mission)
    ADP->>HS: aretain(bank_id, content, document_id=case_id, metadata, tags)
    HS-->>ADP: RetainResponse(success=True, items_count)
    ADP-->>UI: RetainMemoryResponse(execution_mode, case_references)
```

### Resilience, Security & Guardrails Implemented in `M01-B` / `M01-C`

1. **Verified-Only Retention Gate:** Any `OffboardingExperience` with `verification_status != "VERIFIED"` is rejected immediately with HTTP `422` (`UNVERIFIED_EXPERIENCE_REJECTED`) before any Hindsight network call occurs.
2. **Pre-Ingestion Sensitive Data Redaction (`sanitization.py`):** Automatically scrubs PEM private keys (`[REDACTED_PRIVATE_KEY]`), GitHub/Groq/Slack/AWS tokens (`ghp_*`, `github_pat_*`, `gsk_*`, `xox*`, `AKIA*`), `Bearer` tokens, `password=`/`api_key=` assignments, and non-synthetic email addresses (allowing synthetic `@*.example` domains while masking real domains as `[REDACTED_EMAIL]`).
3. **Bounded Retries & Explicit Timeouts:** Every SDK call executes inside `asyncio.wait_for(..., timeout=HINDSIGHT_TIMEOUT_SECONDS)`. Transient `429` rate limits, `5xx` server errors, timeouts, and network errors retry up to `max_retries` with bounded backoff; `401`/`403` authentication errors fail immediately without retry loops.
4. **Normalized Provider Errors:** Upstream exceptions map to clean JSON envelopes (`MEMORY_NOT_CONFIGURED`, `HINDSIGHT_AUTH_FAILED`, `HINDSIGHT_RATE_LIMITED`, `HINDSIGHT_TIMEOUT`, `HINDSIGHT_INVALID_RESPONSE`, `HINDSIGHT_UNAVAILABLE`) with zero secret exposure.
5. **Live vs. Mock Transparency:** Every memory endpoint returns `execution_mode: "live" | "mock" | "unconfigured"`. Failed live calls are never masked with fabricated fallback responses.

---

## 3. Application Memory Endpoints (`M01-D`)

- `GET /api/memory/status` — Verifies credential configuration, probes Hindsight bank reachability (`acreate_bank` + optional `aget_version`), and reports SDK version (`1.3.2`) and `execution_mode`.
- `POST /api/memory/retain` — Validates and sanitizes a `VERIFIED` `OffboardingExperience` (using `document_id=case_id` to prevent duplicate credit waste) and stores it in `HINDSIGHT_BANK_ID`.
- `POST /api/memory/recall` — Queries Hindsight TEMPR multi-strategy search and extracts normalized `case_references` (e.g., `["EXIT-001"]`) from document IDs, metadata, tags, and text.
- `POST /api/memory/reflect` — Executes grounded Hindsight reflection (`include_facts=True`) with mission/context guardrails instructing the model to recommend credential verification **when applicable** without asserting unverified credential ownership.
