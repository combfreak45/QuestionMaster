"""Shared paths and domain constants for QuestionMaster."""

import os
from pathlib import Path

_PKG_PARENT = Path(__file__).resolve().parent.parent
SKILL_DIR = _PKG_PARENT.parent if _PKG_PARENT.name == "scripts" else _PKG_PARENT
SEED_DB_PATH = SKILL_DIR / "assets" / "questions.db"

_repo_raw = SKILL_DIR.parents[2] / "data" / "raw_questions.json" if len(SKILL_DIR.parents) >= 3 else Path("data/raw_questions.json")
_skill_raw = SKILL_DIR / "data" / "raw_questions.json"
RAW_JSON_PATH = _skill_raw if _skill_raw.exists() else _repo_raw

_env_db = os.environ.get("QUESTIONMASTER_DB")
DB_PATH = Path(_env_db).expanduser() if _env_db else Path.home() / ".questionmaster" / "questionmaster.db"

DIFFICULTIES = ("Easy", "Medium", "Hard")

OUTCOME_LABELS = {
    1: "Solved in one go",
    2: "Solved with hint",
    3: "Could not solve",
}

OUTCOME_TARGETS = {
    1: 1.0,
    2: 0.55,
    3: 0.0,
}

# Core interview topics to prioritize when exploring unseen topics.
CORE_TOPICS = (
    "Array",
    "Hash Table",
    "Two Pointers",
    "Sliding Window",
    "Stack",
    "Binary Search",
    "Linked List",
    "Tree",
    "Binary Tree",
    "Depth-First Search",
    "Breadth-First Search",
    "Heap (Priority Queue)",
    "Backtracking",
    "Graph",
    "Dynamic Programming",
    "Greedy",
    "Trie",
)
