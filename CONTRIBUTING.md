# Contributing to QuestionMaster

Contributions are welcome! Whether it's improving adaptive scoring, adding study-plan filters, or polishing skill compatibility across AI agents, here is how to get started.

## Testing Changes Safely

Always set `QUESTIONMASTER_DB` to a temporary path when testing so you don't modify your personal `~/.questionmaster/questionmaster.db`:

```bash
QUESTIONMASTER_DB=/tmp/qm_test.db python .agents/skills/question-master/scripts/qm.py next --json
QUESTIONMASTER_DB=/tmp/qm_test.db python .agents/skills/question-master/scripts/qm.py hint 1 1
QUESTIONMASTER_DB=/tmp/qm_test.db python .agents/skills/question-master/scripts/qm.py log 1 1
QUESTIONMASTER_DB=/tmp/qm_test.db python .agents/skills/question-master/scripts/qm.py stats
```

On Windows PowerShell:

```powershell
$env:QUESTIONMASTER_DB = "$env:TEMP\qm_test.db"
python .agents/skills/question-master/scripts/qm.py next --json
python .agents/skills/question-master/scripts/qm.py stats
```

## Guidelines

- **Keep the skill self-contained:** All runtime code and seed data should live inside `.agents/skills/question-master/` with standard-library Python only (no external pip dependencies) so anyone can copy the folder and use it immediately.
- **Keep `assets/questions.db` clean:** Never commit personal attempt history (`attempts` or `topic_capability` rows) into `assets/questions.db`.
- **Cross-agent compatibility:** Keep `.agents/skills/question-master/SKILL.md` agent-agnostic so it works in Claude Code, Antigravity, Codex, Gemini CLI, and Cursor.
