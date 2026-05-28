# AfekaTA

Multi-agent + RAG teaching assistant for Afeka College's **Data Structures** course.
A Python (FastAPI) backend answers student questions grounded in the course materials,
with precise references (file + page), while enforcing lecturer-defined rules.
See **[AGENTS.md](AGENTS.md)** for the full architecture and developer guide.

## Repo layout

- `backend/` — FastAPI app, multi-agent pipeline (Router → Policy → Retrieval → Tutor →
  Difficulty), and the **prebuilt RAG index** (committed, so it runs out of the box).
- `frontend/` — React + Vite SPA web UI (chat, lecturer panel, dashboard, share).
- `AGENTS.md` — architecture & contributor guide.
- `פיצ'רים AfekaTA.md` — the feature spec.

> Course-material PDFs are **not** in the repo (they're large). The prebuilt vector index
> in `backend/data/index/` is committed, so the app runs without them. To re-ingest, obtain
> the materials and run `backend/scripts/build_index.py`.

## Quickstart (backend)

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
copy .env.example .env       # then set OPENAI_API_KEY in .env
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/ for the built-in demo UI, or `/docs` for the interactive API.

## Quickstart (frontend)

```powershell
cd frontend
npm install
copy .env.example .env       # optionally set VITE_API_BASE to the backend URL
npm run dev                  # Vite dev server (proxies /api to the backend)
```

Build for production with `npm run build`. Set `VITE_API_BASE` to the deployed backend
(e.g. `https://vilebite-afekata.hf.space`) when not served same-origin.

## Live demo

Hosted on Hugging Face Spaces: **https://vilebite-afekata.hf.space**

## Notes

- **Never commit API keys.** `.env` is gitignored; use `backend/.env.example` as a template.
- The committed SQLite DB (`backend/data/afekata.db`) holds sample data and is recreated
  automatically on startup if deleted.
- OpenAI only (LLM + embeddings); models are configurable via env
  (`CHAT_MODEL`, `EMBED_MODEL`).
