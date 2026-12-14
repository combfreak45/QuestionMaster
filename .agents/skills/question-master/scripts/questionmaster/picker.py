"""Adaptive question selection based on topic+difficulty capability and spaced repetition."""

from __future__ import annotations

import random
import sqlite3
from typing import Any

from questionmaster.capability import get_capability_map
from questionmaster.config import CORE_TOPICS


def choose_target_bucket(
    conn: sqlite3.Connection,
    topic_filter: str | None,
    difficulty_filter: str | None,
) -> tuple[str | None, str | None, str]:
    """Decide which (topic, difficulty) bucket to target next and explain why."""
    cap = get_capability_map(conn)

    if topic_filter and difficulty_filter:
        return topic_filter, difficulty_filter, f"User requested {topic_filter} ({difficulty_filter})."

    if topic_filter:
        easy = cap.get((topic_filter, "Easy"))
        med = cap.get((topic_filter, "Medium"))
        if easy is None:
            return topic_filter, "Easy", f"Starting baseline in {topic_filter} with Easy."
        if easy["score"] < 0.60:
            return topic_filter, "Easy", f"Building fundamentals in {topic_filter} (Easy score: {easy['score']:.2f})."
        if med is None or med["score"] < 0.75:
            return topic_filter, "Medium", f"Stepping up to Medium in {topic_filter}."
        return topic_filter, "Hard", f"Strong in {topic_filter} Medium ({med['score']:.2f}); trying Hard."

    if difficulty_filter:
        weak = [
            (t, r["score"])
            for (t, d), r in cap.items()
            if d == difficulty_filter and r["score"] < 0.65
        ]
        if weak:
            weak.sort(key=lambda x: x[1])
            chosen_topic, score = weak[0]
            return chosen_topic, difficulty_filter, f"Targeting weak {difficulty_filter} topic: {chosen_topic} (score: {score:.2f})."
        return None, difficulty_filter, f"Picking a {difficulty_filter} problem."

    # Smart Mode: balance weak areas, difficulty level-ups, and unseen core topics.
    weak_buckets: list[tuple[float, str, str]] = [
        (row["score"], topic, diff)
        for (topic, diff), row in cap.items()
        if diff in ("Easy", "Medium") and row["score"] < 0.62
    ]

    level_up_buckets: list[tuple[str, str]] = []
    for (topic, diff), row in cap.items():
        if diff == "Easy" and row["score"] >= 0.70 and (topic, "Medium") not in cap:
            level_up_buckets.append((topic, "Medium"))
        elif diff == "Medium" and row["score"] >= 0.78 and (topic, "Hard") not in cap:
            level_up_buckets.append((topic, "Hard"))

    seen_topics = {t for (t, _) in cap.keys()}
    unseen_core = [t for t in CORE_TOPICS if t not in seen_topics]

    roll = random.random()
    if weak_buckets and roll < 0.55:
        weak_buckets.sort(key=lambda x: x[0])
        score, topic, diff = random.choice(weak_buckets[:3])
        return topic, diff, f"Targeting weak area: {topic} ({diff}, capability score {score:.2f})."

    if level_up_buckets and roll < 0.80:
        topic, diff = random.choice(level_up_buckets)
        return topic, diff, f"Leveling up in {topic} to {diff} based on strong prior solves."

    if unseen_core:
        topic = random.choice(unseen_core)
        return topic, "Easy", f"Exploring new core topic: {topic} (Easy) to map your baseline."

    if weak_buckets:
        weak_buckets.sort(key=lambda x: x[0])
        score, topic, diff = weak_buckets[0]
        return topic, diff, f"Reinforcing {topic} ({diff}, score {score:.2f})."

    return None, None, "Picking a fresh unsolved question."


def pick_question(
    conn: sqlite3.Connection,
    topic_filter: str | None = None,
    difficulty_filter: str | None = None,
) -> tuple[sqlite3.Row, str] | tuple[None, str]:
    """Select the next question using capability targeting and spaced repetition."""
    if not topic_filter and not difficulty_filter and random.random() < 0.20:
        recent_ids = {
            r[0]
            for r in conn.execute(
                "SELECT question_id FROM attempts ORDER BY id DESC LIMIT 3"
            ).fetchall()
        }
        review_candidates = conn.execute(
            """
            SELECT q.* FROM questions q
            WHERE q.id IN (
                SELECT question_id FROM attempts
                GROUP BY question_id
                HAVING MAX(CASE WHEN outcome = 1 THEN 1 ELSE 0 END) = 0
            )
            """
        ).fetchall()
        review_candidates = [q for q in review_candidates if q["id"] not in recent_ids]
        if review_candidates:
            return random.choice(review_candidates), (
                "Spaced repetition: revisiting a problem you previously needed hints on or could not solve."
            )

    target_topic, target_diff, reason = choose_target_bucket(conn, topic_filter, difficulty_filter)

    def query_unsolved(topic: str | None, diff: str | None) -> list[sqlite3.Row]:
        sql = """
            SELECT DISTINCT q.* FROM questions q
            LEFT JOIN question_topics qt ON q.id = qt.question_id
            WHERE q.id NOT IN (SELECT DISTINCT question_id FROM attempts WHERE outcome = 1)
        """
        params: list[Any] = []
        if topic:
            sql += " AND LOWER(qt.topic) = LOWER(?)"
            params.append(topic)
        if diff:
            sql += " AND q.difficulty = ?"
            params.append(diff)
        return conn.execute(sql, params).fetchall()

    candidates = query_unsolved(target_topic, target_diff)
    if not candidates and target_topic:
        candidates = query_unsolved(target_topic, None)
        if candidates:
            reason += " (relaxed difficulty)"
    if not candidates:
        candidates = query_unsolved(None, target_diff)
    if not candidates:
        candidates = query_unsolved(None, None)

    if not candidates:
        return None, "No unsolved questions remaining in the dataset!"

    return random.choice(candidates), reason
