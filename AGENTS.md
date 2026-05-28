# AGENTS.md — AfekaTA

> Living guide for working in this repo. Update it as the project evolves.
> Last updated: 2026-05-28

## What this is

**AfekaTA** is a multi-agent, RAG-based Teaching Assistant chatbot for Afeka College's
**Data Structures** course (מבני נתונים). It answers student questions grounded in the
course materials, with **precise references** to the source slides/PDFs, while respecting
**lecturer-defined rules** (scope, whether final assignment answers are allowed, etc.).

This is a **POC**. The course material is currently **hard-coded** (the PDFs/PPTX in
`מבני נתונים הרצאה - מרוכז - .../`). Automatic Moodle integration is future vision only.

## Hard requirements (from the user)

1. **Multi-agent architecture** — non-negotiable. Distinct agents with distinct roles,
   coordinated by an orchestrator. Not a single monolithic prompt.
2. **RAG** — answers must be retrieved from and grounded in the course materials, with
   exact citations (file + page).
3. **Python backend exposed as a REST API** that the **React + Vite SPA** frontend (in
   `frontend/`, built by us) consumes. So: clean JSON API + permissive CORS.
4. **OpenAI only** for LLM + embeddings (temporary key in `backend/.env`, to be swapped).

## Feature priority (from `פיצ'רים AfekaTA.md`, in file order = priority order)

Lecturer side:
1. Upload assignments manually + define rules/guidance (scope of taught material, source
   basis, whether the bot may give final answers to assignment questions). **highest**
2. Dashboard with insights on student difficulty — which topics are asked about most
   (UI built in our React + Vite SPA; backend provides aggregated data).
3. Share the built chat with students.
4. Auto Moodle integration — **vision only, not implemented** (material is hard-coded).

Student side:
1. Chat with the lecturer's bot; every answer carries precise references. **highest**
2. Personal tracking of the student's difficulties during the chat (feeds lecturer #2).
3. WhatsApp integration (`@TA` trigger). **lowest** — needs external infra.

## Architecture

```
Student msg ─▶ Orchestrator
                 ├─ RouterAgent     classify intent + detect topic
                 ├─ PolicyAgent     apply lecturer rules (scope filter, answer mode)
                 ├─ RetrievalAgent  semantic search over course material → cited chunks
                 ├─ TutorAgent      grounded Hebrew answer + inline references
                 └─ DifficultyAgent classify topic/struggle → log for dashboard
```

Each agent = its own module + prompt + (usually) its own OpenAI call. The orchestrator wires
them into a pipeline and assembles the response.

### Layout

```
AfekaTA/
├─ AGENTS.md                      ← this file
├─ פיצ'רים AfekaTA.md             ← feature spec (source of truth for scope)
├─ מבני נתונים הרצאה - מרוכז .../ ← hard-coded course materials (PDF/PPTX/PPS/DOC)
└─ backend/
   ├─ .env / .env.example         ← secrets + config (.env is gitignored)
   ├─ requirements.txt
   ├─ app/
   │  ├─ config.py                ← settings; loads .env with OVERRIDE (see gotcha)
   │  ├─ main.py                  ← FastAPI app + CORS + router wiring
   │  ├─ rag/
   │  │  ├─ extractors.py         ← PDF/PPTX/DOCX → text per page
   │  │  ├─ ingest.py             ← walk materials → chunk → embed → store
   │  │  └─ vector_store.py       ← numpy cosine store, persisted, topic/scope filter
   │  ├─ agents/
   │  │  ├─ base.py               ← OpenAI client + JSON-call helpers
   │  │  ├─ router_agent.py
   │  │  ├─ policy_agent.py
   │  │  ├─ retrieval_agent.py
   │  │  ├─ tutor_agent.py
   │  │  ├─ difficulty_agent.py
   │  │  └─ orchestrator.py
   │  ├─ storage/
   │  │  └─ db.py                 ← sqlite3: assignments, policy, conversations, difficulty
   │  └─ api/
   │     ├─ chat.py               ← student chat
   │     ├─ lecturer.py           ← assignments + policy
   │     └─ dashboard.py          ← insights + student progress
   ├─ scripts/build_index.py      ← build/rebuild the vector index
   └─ data/                       ← index files + sqlite db (gitignored)
```

## Critical gotchas

- **`.env` MUST be loaded with `override=True`.** This machine has a STALE system-level
  `OPENAI_API_KEY` (ends `KwJDcA`) that shadows the project key. `os.environ.setdefault`
  or `load_dotenv()` without override silently uses the bad key → 401. The working key
  ends `FO9moA` and lives in `backend/.env`.
- **Windows console is cp1252.** Hebrew prints crash with `UnicodeEncodeError`. Run Python
  with `-X utf8` / `PYTHONUTF8=1`, and write files as UTF-8.
- **Course PDFs HAVE a text layer** (verified) — no OCR needed. Hebrew extracts cleanly
  via `pypdf`. Some old formats (`.pps`, `.doc`) are harder; handle best-effort.
- **Topic = folder name.** Each subfolder under the materials dir is a course topic
  (מחסנית, עצים, ...). Used for scope filtering and difficulty dashboard grouping.

## How to run

```powershell
cd backend
.\.venv\Scripts\python.exe scripts\build_index.py      # one-time / after material changes
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```

API docs at http://localhost:8000/docs . CORS is open so the frontend SPA can call it.

## Deployment (Hugging Face Space — Docker)

Live: **https://vilebite-afekata.hf.space** · manage: https://huggingface.co/spaces/vilebite/AfekaTA

- **SDK:** Docker. `Dockerfile` (in `backend/`) runs uvicorn on **port 7860** (HF requirement)
  as a non-root UID-1000 user. `README.md` carries the HF metadata (`sdk: docker`, `app_port: 7860`).
- **Hardware:** `cpu-basic` (free). No GPU needed — OpenAI does the heavy lifting.
- **Secrets:** `OPENAI_API_KEY` is a **Space secret** (Settings → Variables and secrets),
  not in the repo. Code reads it from env; `.env` is never uploaded.
- **Index ships prebuilt:** `data/index/` (embeddings.npy via LFS + meta.json) is committed,
  so the Space does not re-embed on boot. The PDFs are NOT uploaded; `/api/admin/reindex`
  won't work on the Space (no materials there) — that's expected.
- **Storage is ephemeral** on the free tier: the SQLite DB (dashboard data, uploaded
  assignments) resets on restart/rebuild. For durable data, attach HF persistent storage
  or switch to an external DB (e.g. free Postgres on Neon/Supabase).
- **Deploy method:** `huggingface_hub.HfApi.upload_folder(...)` with a write token (handles
  LFS automatically — cleaner than git on Windows). The Space free tier sleeps after ~48h idle.

## Conventions

- All user-facing text (answers, errors surfaced to students) in **Hebrew**.
- Models configurable in `.env` (`CHAT_MODEL`, `EMBED_MODEL`). Defaults: `gpt-4o-mini`,
  `text-embedding-3-small` (1536-dim).
- Keep deps lean. Prefer stdlib (`sqlite3`, numpy) over heavy frameworks.
- Never commit `.env` or print the API key.

## Pipeline behavior notes (learned while building)

- **Content questions always retrieve.** The RouterAgent's `needs_retrieval` flag is NOT
  trusted to turn retrieval off — the model sometimes returns `false` for clear course
  questions. Retrieval runs whenever intent ∈ {course_question, assignment_help}.
- **Topic is grounded in retrieval, not the router's guess.** The router's topic guess is
  unreliable; the authoritative topic comes from the top retrieved chunks. Used for the
  difficulty dashboard and out-of-scope detection.
- **Out-of-scope detection** (lecturer "up to here" rule): a question is out of scope when
  the single best-matching chunk's topic is outside the allowed set AND it out-scores the
  best in-scope chunk by a margin (`policy_agent._SCOPE_MARGIN`). This correctly keeps
  questions spanning two in-scope topics (e.g. "stack via two queues") in scope while
  catching an excluded subtopic of an included topic (e.g. red-black trees under "trees").
  Independently, answer retrieval is always scope-filtered, so excluded material is never
  taught even if the flag is wrong.
- **Guardrail (no final assignment answers)** is deterministic in `policy_agent`, not left
  to the model: `assignment_help` intent + `allow_final_answers=false` ⇒ guidance mode.

## API surface (what the frontend calls)

- `POST /api/chat` `{message, session_id?}` → `{session_id, answer, references[], intent, topic, difficulty, out_of_scope}`
- `GET/PUT /api/lecturer/policy` — rules (scope, allow_final_answers, source, custom notes)
- `GET /api/lecturer/topics` — topic list for the scope-selection UI
- `GET/POST/DELETE /api/lecturer/assignments` — upload (text or PDF/DOCX/PPTX) + manage
- `GET /api/dashboard/insights` — overview + difficulty-by-topic + recent hard questions
- `GET /api/dashboard/student/{session_id}` — per-student difficulty tracking
- `GET /api/share/config` — bot metadata for the student chat widget/link
- `GET /api/health`, `GET /api/topics`, `POST /api/admin/reindex`

Interactive docs: http://localhost:8000/docs

## Status

- [x] Env verified, PDF extraction verified, OpenAI key verified
- [x] RAG ingestion + vector store (2177 chunks across 25 topics)
- [x] Multi-agent pipeline (Router → Policy → Retrieval → Tutor → Difficulty)
- [x] Storage layer (SQLite: policy, assignments, messages, difficulty_events)
- [x] FastAPI endpoints + CORS for the frontend SPA
- [x] End-to-end verification (chat+refs, guidance guardrail, scope detection, dashboard)

### Frontend
- **React + Vite SPA in `frontend/`** — the production web UI (chat, lecturer panel,
  dashboard, share), replacing the dropped BASE44 plan. Talks to the API via `src/api.js`
  using `VITE_API_BASE` (empty = same-origin / Vite dev proxy). The page served by the
  backend at `/` is a separate dev-only demo UI.

### Not yet built
- WhatsApp integration (`@TA` trigger) — student feature #3, needs external infra.
- Moodle auto-ingestion — explicitly vision-only; material stays hard-coded.
