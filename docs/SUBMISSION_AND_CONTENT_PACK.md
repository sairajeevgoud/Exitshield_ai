# ExitShield AI — GitHub Submission Checklist & Team Content Pack

## 1. GitHub Submission Readiness Checklist

- [x] Modular repository structure (`backend/`, `frontend/`, `docs/`, `scripts/`, `data/`).
- [x] `.gitignore` excludes `.env`, `.venv/`, `frontend/node_modules/`, `frontend/dist/`, `data/*.db`, and caches.
- [x] Zero API keys, bearer tokens, or real employee PII in tracked files.
- [x] Reproducible Windows startup scripts ([scripts/start_exitshield.ps1](file:///C:/ExitShieldAI/scripts/start_exitshield.ps1), [scripts/start_backend.ps1](file:///C:/ExitShieldAI/scripts/start_backend.ps1), [scripts/start_frontend.ps1](file:///C:/ExitShieldAI/scripts/start_frontend.ps1)).
- [x] Complete documentation covering architecture, Hindsight `Retain`/`Recall`/`Reflect`, evaluation results, and known limitations.
- [ ] **Team Action:** Configure Git `user.name` / `user.email`, create commit, create/link GitHub repository, and push.
- [ ] **Team Action:** Complete mandatory participant usage of **Band AI Desktop**.
- [ ] **Team Action:** Record and upload the demo video explaining Hindsight usage.
- [ ] **Team Action:** Publish individual content deliverables (articles / social media posts) for all team members once the official content guide is shared.
- [ ] **Team Action:** Deliver live hackathon presentation to judges.

---

## 2. Draft Technical Article (Ready for Team Customization)

### Title: Why Static Offboarding Checklists Repeat Security Incidents — And How Persistent Agent Memory Fixes It

Every engineering and security team knows the sinking feeling of discovering an orphaned SSH deploy key, an unrotated webhook token, or a broken nightly ETL pipeline weeks after an employee left. Most companies do not fail offboarding out of negligence; they fail because **static HR/IT checklists do not learn from past exits**.

When an auditor catches a missed non-SSO credential during one offboarding review, that discovery usually ends up buried in a Slack thread or a closed Jira ticket. Two quarters later, when the next Software Engineer leaves, the exact same static checklist runs—and the exact same blind spot repeats.

For **HackWithHyderabad 4.0**, we built **ExitShield AI**, a memory-powered employee offboarding assurance agent built on **FastAPI**, **React + React Flow**, and **Hindsight** persistent memory (`Retain`, `Recall`, and `Reflect`).

#### Separating Deterministic Policy from Persistent Experience
In ExitShield AI, we deliberately separated controls into three transparent layers:
1. **Baseline Policy Controls:** Standard directory SSO, VPN, hardware return, and HR sign-off.
2. **Current Resource & Continuity Analysis:** Deterministic checks driven by the departing employee's assigned applications—ensuring sole-owner service principals (like an overnight billing ETL DAG) are transferred *before* credentials are revoked.
3. **Hindsight Organizational Memory (`Retain` → `Recall` → `Reflect`):**
   - **Retain:** Only human-verified audit discoveries (with automatic secret/PII redaction and duplicate protection) are written to our isolated Hindsight memory bank.
   - **Recall:** When a new exit case opens, ExitShield AI queries Hindsight for matching role, department, and application precedents, while filtering out unrelated departmental noise.
   - **Reflect:** Hindsight synthesizes conditional assurance guidance (*"verify when applicable"*) without asserting unverified credential ownership.

#### Proving Real Cross-Case Learning
In our live verification against Hindsight Cloud, assessing `CASE-001` recalled `EXIT-001` (repository deploy credentials). After human verification uncovered and retained `EXIT-002` (an unrotated staging webhook), assessing `CASE-002` immediately recalled **both `EXIT-001` and `EXIT-002`**, dynamically adding the newly learned webhook check to the second employee's exit plan.

ExitShield AI is a functional hackathon MVP using synthetic data—not a production IAM controller—but it demonstrates a practical blueprint for compliance agents that genuinely accumulate institutional wisdom over time.

---

## 3. Draft Social Media Post (LinkedIn / X)

Built **ExitShield AI** for **HackWithHyderabad 4.0** (Operations & Support — Compliance & Audit)!

Static employee offboarding checklists keep repeating the same mistakes because post-exit security discoveries never feed back into the next offboarding plan.

With **ExitShield AI**, every human-verified offboarding discovery makes the next exit safer:
- **Retain** verified post-exit blind spots (with secret & PII scrubbing) into **Hindsight** persistent memory
- **Recall & Reflect** on matching role/resource precedents while filtering irrelevant noise
- Visualize non-SSO tokens & sole-owner continuity blast radius with **React Flow**
- Verify every control and export an evidence-based **Exit Assurance Report** (Markdown & JSON)

Tech stack: Python / FastAPI / SQLite + React / TypeScript / Tailwind CSS / React Flow + Hindsight Cloud.

*(Hackathon MVP built strictly on synthetic datasets — zero live account mutations.)*

#HackWithHyderabad #AgenticAI #PersistentMemory #Hindsight #Compliance #DevSecOps #FastAPI #React

