@AGENTS.md

## Claude Code specifics
- Hooks in `.claude/settings.json` auto-format edited files, block edits to protected files
  (applied migrations, generated API client, `.env`, OpenAPI schema) and block dangerous shell commands.
  If a hook blocks you, follow its message instead of working around it.
- Slash commands: `/new-module <name>`, `/review`. Subagent: `architecture-reviewer`.
- Plan first for anything touching `kernel/`; it affects every module.
