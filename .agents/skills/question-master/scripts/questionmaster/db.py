"""SQLite connection, schema management, dataset import, and question lookup."""

from __future__ import annotations

import json
import shutil
import sqlite3
from pathlib import Path

from questionmaster.config import DB_PATH, DIFFICULTIES, RAW_JSON_PATH, SEED_DB_PATH


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection with row factory enabled."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path != SEED_DB_PATH and not db_path.exists() and SEED_DB_PATH.exists():
        shutil.copy2(SEED_DB_PATH, db_path)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Create database tables if they do not exist."""
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY,
            frontend_id TEXT NOT NULL,
            title TEXT NOT NULL,
            slug TEXT NOT NULL UNIQUE,
            difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
            topics TEXT NOT NULL,
            hints TEXT NOT NULL,
            url TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS question_topics (
            question_id INTEGER NOT NULL,
            topic TEXT NOT NULL,
            PRIMARY KEY (question_id, topic),
            FOREIGN KEY (question_id) REFERENCES questions(id)
        );

        CREATE TABLE IF NOT EXISTS attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            question_id INTEGER NOT NULL,
            outcome INTEGER NOT NULL CHECK (outcome IN (1, 2, 3)),
            notes TEXT,
            created_at TEXT NOT NULL,
            FOREIGN KEY (question_id) REFERENCES questions(id)
        );

        CREATE TABLE IF NOT EXISTS topic_capability (
            topic TEXT NOT NULL,
            difficulty TEXT NOT NULL CHECK (difficulty IN ('Easy', 'Medium', 'Hard')),
            score REAL NOT NULL DEFAULT 0.5,
            attempts_count INTEGER NOT NULL DEFAULT 0,
            one_go_count INTEGER NOT NULL DEFAULT 0,
            hint_count INTEGER NOT NULL DEFAULT 0,
            fail_count INTEGER NOT NULL DEFAULT 0,
            last_attempted_at TEXT,
            PRIMARY KEY (topic, difficulty)
        );

        CREATE INDEX IF NOT EXISTS idx_qt_topic ON question_topics(topic);
        CREATE INDEX IF NOT EXISTS idx_q_diff ON questions(difficulty);
        CREATE INDEX IF NOT EXISTS idx_attempts_qid ON attempts(question_id);
        """
    )
    conn.commit()


def import_questions(conn: sqlite3.Connection, json_path: Path = RAW_JSON_PATH) -> int:
    """Load questions from the local JSON dataset into SQLite."""
    if not json_path.exists():
        raise FileNotFoundError(f"Dataset not found at {json_path}")

    with json_path.open("r", encoding="utf-8") as f:
        payload = json.load(f)

    raw_list = payload.get("questions", []) if isinstance(payload, dict) else payload
    inserted = 0

    for item in raw_list:
        slug = (item.get("problem_slug") or "").strip()
        title = (item.get("title") or "").strip()
        difficulty = (item.get("difficulty") or "").strip()
        if not slug or not title or difficulty not in DIFFICULTIES:
            continue

        raw_id = item.get("frontend_id") or item.get("problem_id")
        try:
            qid = int(str(raw_id).strip())
        except (TypeError, ValueError):
            continue

        topics = [t.strip() for t in item.get("topics", []) if isinstance(t, str) and t.strip()]
        hints = [h for h in item.get("hints", []) if isinstance(h, str) and h.strip()]
        url = f"https://leetcode.com/problems/{slug}/"

        conn.execute(
            """
            INSERT OR REPLACE INTO questions (id, frontend_id, title, slug, difficulty, topics, hints, url)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                qid,
                str(raw_id),
                title,
                slug,
                difficulty,
                json.dumps(topics),
                json.dumps(hints),
                url,
            ),
        )
        conn.execute("DELETE FROM question_topics WHERE question_id = ?", (qid,))
        for topic in topics:
            conn.execute(
                "INSERT OR IGNORE INTO question_topics (question_id, topic) VALUES (?, ?)",
                (qid, topic),
            )
        inserted += 1

    conn.commit()
    return inserted


def ensure_initialized(conn: sqlite3.Connection) -> None:
    """Ensure schema exists and questions table is populated."""
    ensure_schema(conn)
    count = conn.execute("SELECT COUNT(*) FROM questions").fetchone()[0]
    if count == 0:
        import_questions(conn)


def resolve_question(conn: sqlite3.Connection, identifier: str) -> sqlite3.Row | None:
    """Find a question by numeric ID or slug."""
    ident = identifier.strip()
    if ident.isdigit():
        row = conn.execute("SELECT * FROM questions WHERE id = ?", (int(ident),)).fetchone()
        if row:
            return row
    return conn.execute("SELECT * FROM questions WHERE slug = ?", (ident.lower(),)).fetchone()
