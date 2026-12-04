# AI agent setup (one source of truth)
`AGENTS.md` is the single source of truth. Every tool file just points to it:

| Tool | File(s) |
|---|---|
| Codex, Cursor, Copilot, Windsurf, Aider, Gemini | `AGENTS.md` (+ nested `backend/`, `frontend/`, `ai-service/`) |
| Claude Code | `CLAUDE.md` (imports AGENTS.md), `.claude/settings.json` hooks, `.claude/commands`, `.claude/agents` |
| Gemini CLI | `GEMINI.md` |
| Cursor | `.cursor/rules/*.mdc` |
| GitHub Copilot | `.github/copilot-instructions.md`, `.github/instructions/*.instructions.md` |
| Windsurf | `.windsurf/rules/` |
| Aider | `.aider.conf.yml` |

Enforcement that works for EVERY tool (they cannot bypass it): `pre-commit` (`make hooks`), `scripts/check.sh`, and CI.
Tool-native hooks (Claude Code) give faster feedback while the agent works, but CI is the real gate.
