# RuleWeave AI — Autonomous Policy Intelligence & Personalised Alert Network

> *Don't chase policy updates. Let the right updates find you.*

RuleWeave AI is a full-stack autonomous policy monitoring, versioning, diffing, impact analysis, source verification, and personalised alerting platform.

## Architecture & Stack
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, TanStack Query, Axios, Recharts, Lucide React, Motion
- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2.0, Alembic, PostgreSQL 16
- **AI & ML:** LangGraph 7-Agent Workflow, Google Gemini API (`google-genai`), ChromaDB RAG, Scikit-learn TF-IDF + LogisticRegression
- **Automation:** Modular Source Connectors (RSS, HTML, PDF) + APScheduler

## Quick Start
```bash
cp .env.example .env
docker compose up --build
```
Or run locally:
```bash
# Backend
cd backend && python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload

# Frontend
cd frontend && npm install && npm run dev
```
