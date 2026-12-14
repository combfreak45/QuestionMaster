"""Command-line interface for QuestionMaster."""

from __future__ import annotations

import argparse
import json
import sys

from questionmaster.capability import get_stats, record_attempt
from questionmaster.config import DB_PATH, DIFFICULTIES, OUTCOME_LABELS
from questionmaster.db import (
    ensure_initialized,
    ensure_schema,
    get_connection,
    import_questions,
    resolve_question,
)
from questionmaster.picker import pick_question


def cmd_init(_: argparse.Namespace) -> None:
    with get_connection() as conn:
        ensure_schema(conn)
        count = import_questions(conn)
    print(f"Initialized database at {DB_PATH} with {count} LeetCode questions.")


def cmd_next(args: argparse.Namespace) -> None:
    with get_connection() as conn:
        ensure_initialized(conn)
        q, reason = pick_question(conn, args.topic, args.difficulty)
        if q is None:
            print(reason)
            return

        topics = json.loads(q["topics"])
        hints = json.loads(q["hints"])
        payload = {
            "id": q["id"],
            "title": q["title"],
            "slug": q["slug"],
            "difficulty": q["difficulty"],
            "topics": topics,
            "url": q["url"],
            "hints_available": len(hints),
            "reason": reason,
        }
        if args.json:
            print(json.dumps(payload, indent=2))
            return

        print(f"[{q['id']}] {q['title']} ({q['difficulty']})")
        print(f"Topics : {', '.join(topics)}")
        print(f"Link   : {q['url']}")
        print(f"Hints  : {len(hints)} available (ask for a hint or run `hint {q['id']}`)")
        print(f"Why    : {reason}")


def cmd_log(args: argparse.Namespace) -> None:
    if args.outcome not in OUTCOME_LABELS:
        print("Outcome must be 1 (Solved in one go), 2 (Solved with hint), or 3 (Could not solve).", file=sys.stderr)
        sys.exit(1)

    with get_connection() as conn:
        ensure_initialized(conn)
        q = resolve_question(conn, args.question)
        if q is None:
            print(f"Question '{args.question}' not found.", file=sys.stderr)
            sys.exit(1)

        topics = record_attempt(conn, q, args.outcome, args.notes)
        print(f"Logged [{q['id']}] {q['title']} ({q['difficulty']}) -> {args.outcome}: {OUTCOME_LABELS[args.outcome]}")
        print(f"Updated capability for: {', '.join(topics)}")


def cmd_hint(args: argparse.Namespace) -> None:
    with get_connection() as conn:
        ensure_initialized(conn)
        q = resolve_question(conn, args.question)
        if q is None:
            print(f"Question '{args.question}' not found.", file=sys.stderr)
            sys.exit(1)

        hints = json.loads(q["hints"])
        if not hints:
            print(f"No built-in hints available for [{q['id']}] {q['title']}.")
            return

        idx = args.index - 1
        if idx < 0 or idx >= len(hints):
            print(f"Hint index must be between 1 and {len(hints)}.")
            return

        print(f"Hint {args.index}/{len(hints)} for [{q['id']}] {q['title']}:")
        print(hints[idx])


def cmd_stats(args: argparse.Namespace) -> None:
    with get_connection() as conn:
        ensure_initialized(conn)
        summary = get_stats(conn, args.topic)

        print(
            f"Total attempts: {summary['total_attempts']} | "
            f"Unique problems solved in 1 go: {summary['solved_one_go']}"
        )

        rows = summary["capabilities"]
        if not rows:
            print("No topic capability data yet. Solve and log a question first!")
            return

        print("\nTopic + Difficulty Capability (0.00 = weak, 1.00 = strong):")
        print(f"{'Topic':<24} {'Diff':<8} {'Score':<6} {'1-Go':<5} {'Hint':<5} {'Fail':<5}")
        print("-" * 58)
        for r in rows:
            print(
                f"{r['topic']:<24} {r['difficulty']:<8} {r['score']:<6.2f} "
                f"{r['one_go_count']:<5} {r['hint_count']:<5} {r['fail_count']:<5}"
            )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="QuestionMaster - Adaptive LeetCode Coach")
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Initialize SQLite DB from local dataset")
    p_init.set_defaults(func=cmd_init)

    p_next = sub.add_parser("next", help="Get the next smart LeetCode question")
    p_next.add_argument("--topic", help="Filter by topic (e.g., 'Dynamic Programming')")
    p_next.add_argument("--difficulty", choices=DIFFICULTIES, help="Filter by difficulty")
    p_next.add_argument("--json", action="store_true", help="Output JSON")
    p_next.set_defaults(func=cmd_next)

    p_log = sub.add_parser("log", help="Log attempt outcome for a question")
    p_log.add_argument("question", help="Question ID or slug (e.g., 1 or two-sum)")
    p_log.add_argument("outcome", type=int, choices=[1, 2, 3], help="1=One go, 2=With hint, 3=Could not solve")
    p_log.add_argument("--notes", help="Optional notes about the attempt")
    p_log.set_defaults(func=cmd_log)

    p_hint = sub.add_parser("hint", help="Show a hint for a question")
    p_hint.add_argument("question", help="Question ID or slug")
    p_hint.add_argument("index", nargs="?", type=int, default=1, help="1-based hint index (default: 1)")
    p_hint.set_defaults(func=cmd_hint)

    p_stats = sub.add_parser("stats", help="Show topic & difficulty capability stats")
    p_stats.add_argument("--topic", help="Filter stats to a specific topic")
    p_stats.set_defaults(func=cmd_stats)

    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    args.func(args)
