"""SQLite persistence (stdlib only).

Tables:
  policy            single-row lecturer ruleset (scope, answer mode, source, notes)
  assignments       lecturer-uploaded assignments (extracted text)
  messages          chat transcript (student + assistant), with topic + references
  difficulty_events per-question difficulty signal — powers the dashboard & student tracking

A new connection is opened per call (FastAPI is multithreaded). SQLite serializes writes;
fine for a POC.
"""
from __future__ import annotations

import json
import sqlite3
import time
from typing import Any

from app.config import settings

DEFAULT_POLICY = {
    "allowed_topics": [],            # [] => all topics in scope
    "allow_final_answers": False,    # False => guide, don't hand final assignment answers
    "source_preference": "material", # "material" | "book" | "recording"
    "custom_instructions": "",
}


def _conn() -> sqlite3.Connection:
    conn = sqlite3.connect(settings.db_path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    with _conn() as c:
        c.executescript(
            """
            CREATE TABLE IF NOT EXISTS policy (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                allowed_topics TEXT NOT NULL,
                allow_final_answers INTEGER NOT NULL,
                source_preference TEXT NOT NULL,
                custom_instructions TEXT NOT NULL,
                updated_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS assignments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                filename TEXT,
                content TEXT NOT NULL,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                topic TEXT,
                refs TEXT,
                created_at REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS difficulty_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                session_id TEXT NOT NULL,
                topic TEXT,
                subtopic TEXT,
                difficulty INTEGER NOT NULL,
                question TEXT,
                created_at REAL NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_msg_session ON messages(session_id);
            CREATE INDEX IF NOT EXISTS idx_diff_topic ON difficulty_events(topic);
            CREATE INDEX IF NOT EXISTS idx_diff_session ON difficulty_events(session_id);
            """
        )
        row = c.execute("SELECT id FROM policy WHERE id = 1").fetchone()
        if row is None:
            c.execute(
                "INSERT INTO policy (id, allowed_topics, allow_final_answers, "
                "source_preference, custom_instructions, updated_at) VALUES (1,?,?,?,?,?)",
                (
                    json.dumps(DEFAULT_POLICY["allowed_topics"]),
                    int(DEFAULT_POLICY["allow_final_answers"]),
                    DEFAULT_POLICY["source_preference"],
                    DEFAULT_POLICY["custom_instructions"],
                    time.time(),
                ),
            )


# ---- policy -------------------------------------------------------------
def get_policy() -> dict[str, Any]:
    with _conn() as c:
        r = c.execute("SELECT * FROM policy WHERE id = 1").fetchone()
    return {
        "allowed_topics": json.loads(r["allowed_topics"]),
        "allow_final_answers": bool(r["allow_final_answers"]),
        "source_preference": r["source_preference"],
        "custom_instructions": r["custom_instructions"],
        "updated_at": r["updated_at"],
    }


def update_policy(patch: dict[str, Any]) -> dict[str, Any]:
    cur = get_policy()
    cur.update({k: v for k, v in patch.items() if v is not None})
    with _conn() as c:
        c.execute(
            "UPDATE policy SET allowed_topics=?, allow_final_answers=?, "
            "source_preference=?, custom_instructions=?, updated_at=? WHERE id=1",
            (
                json.dumps(cur["allowed_topics"]),
                int(cur["allow_final_answers"]),
                cur["source_preference"],
                cur["custom_instructions"],
                time.time(),
            ),
        )
    return get_policy()


# ---- assignments --------------------------------------------------------
def add_assignment(title: str, content: str, filename: str | None) -> dict:
    with _conn() as c:
        cur = c.execute(
            "INSERT INTO assignments (title, filename, content, created_at) VALUES (?,?,?,?)",
            (title, filename, content, time.time()),
        )
        aid = cur.lastrowid
    return get_assignment(aid)


def get_assignment(aid: int) -> dict | None:
    with _conn() as c:
        r = c.execute("SELECT * FROM assignments WHERE id=?", (aid,)).fetchone()
    return dict(r) if r else None


def list_assignments() -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT id, title, filename, length(content) AS content_len, created_at "
            "FROM assignments ORDER BY created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def delete_assignment(aid: int) -> bool:
    with _conn() as c:
        cur = c.execute("DELETE FROM assignments WHERE id=?", (aid,))
    return cur.rowcount > 0


# ---- chat transcript ----------------------------------------------------
def log_message(
    session_id: str, role: str, content: str, topic: str | None = None,
    refs: list[dict] | None = None,
) -> None:
    with _conn() as c:
        c.execute(
            "INSERT INTO messages (session_id, role, content, topic, refs, created_at) "
            "VALUES (?,?,?,?,?,?)",
            (session_id, role, content, topic,
             json.dumps(refs, ensure_ascii=False) if refs else None, time.time()),
        )


def get_history(session_id: str, limit: int = 10) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT role, content FROM messages WHERE session_id=? "
            "ORDER BY id DESC LIMIT ?",
            (session_id, limit),
        ).fetchall()
    return [dict(r) for r in reversed(rows)]


# ---- difficulty signals -------------------------------------------------
def log_difficulty(
    session_id: str, topic: str | None, subtopic: str | None,
    difficulty: int, question: str | None,
) -> None:
    with _conn() as c:
        c.execute(
            "INSERT INTO difficulty_events (session_id, topic, subtopic, difficulty, "
            "question, created_at) VALUES (?,?,?,?,?,?)",
            (session_id, topic, subtopic, int(difficulty), question, time.time()),
        )


# ---- dashboard aggregations --------------------------------------------
def difficulty_by_topic() -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT topic, COUNT(*) AS questions, "
            "ROUND(AVG(difficulty),2) AS avg_difficulty, "
            "SUM(CASE WHEN difficulty >= 4 THEN 1 ELSE 0 END) AS hard_count "
            "FROM difficulty_events WHERE topic IS NOT NULL "
            "GROUP BY topic ORDER BY questions DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def recent_hard_questions(limit: int = 20) -> list[dict]:
    with _conn() as c:
        rows = c.execute(
            "SELECT topic, subtopic, difficulty, question, created_at "
            "FROM difficulty_events WHERE difficulty >= 4 "
            "ORDER BY created_at DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(r) for r in rows]


def overview_counts() -> dict:
    with _conn() as c:
        sessions = c.execute(
            "SELECT COUNT(DISTINCT session_id) AS n FROM messages"
        ).fetchone()["n"]
        questions = c.execute(
            "SELECT COUNT(*) AS n FROM difficulty_events"
        ).fetchone()["n"]
        avg = c.execute(
            "SELECT ROUND(AVG(difficulty),2) AS a FROM difficulty_events"
        ).fetchone()["a"]
    return {"sessions": sessions, "questions": questions, "avg_difficulty": avg}


def student_progress(session_id: str) -> dict:
    with _conn() as c:
        by_topic = c.execute(
            "SELECT topic, COUNT(*) AS questions, ROUND(AVG(difficulty),2) AS avg_difficulty "
            "FROM difficulty_events WHERE session_id=? AND topic IS NOT NULL "
            "GROUP BY topic ORDER BY avg_difficulty DESC",
            (session_id,),
        ).fetchall()
        total = c.execute(
            "SELECT COUNT(*) AS n FROM difficulty_events WHERE session_id=?",
            (session_id,),
        ).fetchone()["n"]
    topics = [dict(r) for r in by_topic]
    struggles = [t for t in topics if (t["avg_difficulty"] or 0) >= 3.5]
    return {
        "session_id": session_id,
        "total_questions": total,
        "by_topic": topics,
        "struggling_topics": [t["topic"] for t in struggles],
    }
