---
title: AfekaTA
emoji: 🎓
colorFrom: indigo
colorTo: blue
sdk: docker
app_port: 7860
pinned: false
---

# AfekaTA

Multi-agent, RAG-based Teaching Assistant for Afeka College's **Data Structures** course.
Answers student questions grounded in the course materials, with precise references
(file + page), and enforces lecturer-defined rules.

## Configuration

Set this as a **Secret** in the Space settings (Settings → Variables and secrets):

- `OPENAI_API_KEY` — your OpenAI key (LLM + embeddings).

Optional variables: `CHAT_MODEL` (default `gpt-4o-mini`), `EMBED_MODEL`
(default `text-embedding-3-small`).

## Endpoints

- `GET /` — demo UI
- `GET /docs` — interactive API docs
- `POST /api/chat` — student chat (returns answer + references)
- `GET/PUT /api/lecturer/policy` — lecturer rules
- `GET/POST/DELETE /api/lecturer/assignments` — assignments
- `GET /api/dashboard/insights` — difficulty insights
- `GET /api/dashboard/student/{session_id}` — per-student tracking

## Notes

- The RAG index (`data/index/`) ships prebuilt, so no rebuild is needed at boot.
- Storage is ephemeral on the free tier: the SQLite DB (dashboard data, uploaded
  assignments) resets on restart/rebuild. For durable data, attach persistent storage
  or point the app at an external database.
