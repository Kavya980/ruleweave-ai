# RuleWeave AI Backend (replacement package)

This folder replaces `ruleweave-ai/backend` in the existing project. It retains the original FastAPI + PostgreSQL + SQLAlchemy + Alembic + LangGraph + ChromaDB architecture and adds dashboard summaries, interests, feedback, saved policies, PDF ingestion/versioning/diffs/evidence, evidence-first policy retrieval, reports, agent-run history, monitoring-run history and admin user/source operations.

## Run locally (Windows PowerShell)

From the **project root** (`ruleweave-ai`):

```powershell
# Docker Desktop must be running
 docker compose up -d postgres

cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API docs: http://127.0.0.1:8000/docs | Health: http://127.0.0.1:8000/health

## Admin account

After migrations, from `backend` with the venv activated:

```powershell
python -m app.scripts.create_admin --email admin@example.com --name "RuleWeave Admin"
```

The script prompts for a password (minimum 12 characters).

## Configuration

The app reads the project-root `.env` when launched from the project root (recommended). Keep the root `.env.example`, create `.env` from it, and set `DATABASE_URL`, a strong random `SECRET_KEY`, and `CORS_ORIGINS`. `GEMINI_API_KEY` enables Gemini-backed features where configured. SMTP variables are optional and required for email delivery. Never commit `.env` or API keys.

## New endpoints

All paths are prefixed with `/api/v1`:

| Endpoint | Purpose |
|---|---|
| `GET /dashboard/summary` | Dashboard metrics and recent changes |
| `GET/PUT /interests` | Read/replace authenticated user's interests |
| `POST /feedback` | Store user feedback |
| `GET /saved-policies`, `POST/DELETE /saved-policies/{policy_id}` | User-scoped saved policies |
| `POST /documents/upload` | PDF extraction, immutable version, clauses, deterministic diff, evidence and alert |
| `POST /knowledge/ask` | Evidence-first clause retrieval with page/section/source citations |
| `POST /reports/generate` | Persist Markdown report from stored change records |
| `GET /agent-runs` | Agent execution history |
| `GET /monitoring/runs` | Monitoring run history |
| `POST /admin/sources` | Admin-only source creation |
| `GET /admin/users` | Admin-only user listing |
| `PATCH /admin/users/{id}/status?active=true` | Admin-only account activation/deactivation |

Existing auth, preferences, sources, manual ingestion, policies, versions, changes, impacts, verification, notifications, reports and admin overview endpoints are retained.

## Capability boundaries — read before demo

This is a working backend foundation, not a claim that every item in the 20-category feature wishlist is production-complete:

- PDF text extraction is implemented. Scanned-PDF OCR is not configured in this build.
- Versioning, content hashing, deterministic line diffing, clause extraction and evidence records are implemented. Automated change severity is heuristic and needs human review.
- `/knowledge/ask` performs database-backed lexical retrieval and returns source/page/section citations. It does not yet synthesize a legal answer with an LLM or use vector retrieval.
- Original LangGraph/Gemini and Chroma integrations remain, but external provider features require credentials and runtime verification.
- Email verification, password-reset email delivery, full source crawling/scheduling, WebSocket streaming, production-grade rate limiting, CI/CD and full E2E coverage still need implementation/configuration.
- Uploaded PDF bytes are parsed in memory; binary document archival is not implemented yet.

Never present automated output as legal advice or an official eligibility decision.
