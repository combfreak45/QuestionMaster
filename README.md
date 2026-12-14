# QuestionMaster

An adaptive LeetCode coach packaged as a portable AI agent skill. It tracks per-`(topic, difficulty)` capability scores in SQLite, picks smart next problems, provides hints, and logs 3-tier attempt outcomes (`1` = solved in one go, `2` = solved with hint, `3` = could not solve).

## Portable Skill Installation

Copy the `.agents/skills/question-master/` folder into your AI agent's global or project skills directory:

- **Claude Code:** `~/.claude/skills/question-master/`
- **Antigravity:** `~/.gemini/config/skills/question-master/`
- **Codex / Gemini CLI / Project-local:** `<project>/.agents/skills/question-master/` (or your agent's global skills folder)

That's it—no additional setup is required.

## How to Use

Just talk to your AI agent in chat:

- *"Give me a LeetCode question"* (or *"Give me a medium array problem"*)
- *"Give me a hint"*
- Report how it went: **`1`** (solved in one go), **`2`** (solved with hint), or **`3`** (could not solve)
- *"Show my stats"* or *"What are my weak topics?"*

## Data Persistence

- On first run, the skill copies `assets/questions.db` to `~/.questionmaster/questionmaster.db`.
- All attempt history and capability scores persist across chats and workspaces in `~/.questionmaster/questionmaster.db`.
- Set `QUESTIONMASTER_DB=/path/to/custom.db` to override the database location.

## Contributing & License

Contributions are welcome! See [CONTRIBUTING.md](CONTRIBUTING.md) for guidelines and how to test changes safely.

Licensed under the [MIT License](LICENSE).

> **Disclaimer:** QuestionMaster is intended for personal and educational interview practice. Problem metadata in the local dataset belongs to its respective owners (LeetCode).
