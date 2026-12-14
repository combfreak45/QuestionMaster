"""Attempt logging, per-(topic, difficulty) capability scoring, and stats."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone

from questionmaster.config import OUTCOME_TARGETS


def get_capability_map(conn: sqlite3.Connection) -> dict[tuple[str, str], sqlite3.Row]:
    """Return a mapping of (topic, difficulty) -> capability row."""
    rows = conn.execute("SELECT * FROM topic_capability").fetchall()
    return {(r["topic"], r["difficulty"]): r for r in rows}


def update_capability(
    conn: sqlite3.Connection,
    topics: list[str],
    difficulty: str,
    outcome: int,
    timestamp: str,
) -> None:
    """Update per-(topic, difficulty) capability scores using exponential moving average."""
    target = OUTCOME_TARGETS[outcome]
    for topic in topics:
        row = conn.execute(
            "SELECT * FROM topic_capability WHERE topic = ? AND difficulty = ?",
            (topic, difficulty),
        ).fetchone()

        if row is None:
            new_score = 0.5 * 0.4 + target * 0.6
            conn.execute(
                """
                INSERT INTO topic_capability
                    (topic, difficulty, score, attempts_count, one_go_count, hint_count, fail_count, last_attempted_at)
                VALUES (?, ?, ?, 1, ?, ?, ?, ?)
                """,
                (
                    topic,
                    difficulty,
                    round(new_score, 4),
                    1 if outcome == 1 else 0,
                    1 if outcome == 2 else 0,
                    1 if outcome == 3 else 0,
                    timestamp,
                ),
            )
        else:
            new_score = max(0.0, min(1.0, row["score"] * 0.65 + target * 0.35))
            conn.execute(
                """
                UPDATE topic_capability
                SET score = ?,
                    attempts_count = attempts_count + 1,
                    one_go_count = one_go_count + ?,
                    hint_count = hint_count + ?,
                    fail_count = fail_count + ?,
                    last_attempted_at = ?
                WHERE topic = ? AND difficulty = ?
                """,
                (
                    round(new_score, 4),
                    1 if outcome == 1 else 0,
                    1 if outcome == 2 else 0,
                    1 if outcome == 3 else 0,
                    timestamp,
                    topic,
                    difficulty,
                ),
            )


def record_attempt(
    conn: sqlite3.Connection,
    question: sqlite3.Row,
    outcome: int,
    notes: str | None = None,
) -> list[str]:
    """Persist an attempt and update capability scores for all topics of the question."""
    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO attempts (question_id, outcome, notes, created_at) VALUES (?, ?, ?, ?)",
        (question["id"], outcome, notes, now),
    )
    topics = json.loads(question["topics"])
    update_capability(conn, topics, question["difficulty"], outcome, now)
    conn.commit()
    return topics


def get_stats(conn: sqlite3.Connection, topic_filter: str | None = None) -> dict:
    """Fetch overall attempt counts and per-(topic, difficulty) capability rows."""
    total_attempts = conn.execute("SELECT COUNT(*) FROM attempts").fetchone()[0]
    solved_one_go = conn.execute(
        "SELECT COUNT(DISTINCT question_id) FROM attempts WHERE outcome = 1"
    ).fetchone()[0]

    if topic_filter:
        rows = conn.execute(
            "SELECT * FROM topic_capability WHERE LOWER(topic) = LOWER(?) ORDER BY difficulty",
            (topic_filter,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM topic_capability ORDER BY score ASC, attempts_count DESC"
        ).fetchall()

    return {
        "total_attempts": total_attempts,
        "solved_one_go": solved_one_go,
        "capabilities": rows,
    }
