# 0003 · Shared agent instructions and hook adapters

Accepted 2026-12-17

The repository needs the same project context and development checks across editors, terminal agents and human commits. Clients discover configuration in different directories and use different event formats.

Keep project policy in AGENTS.md and the three service instruction files. Keep progress in docs/memory. Use scripts/agent_hook.py to normalize events and share the existing shell, file, formatting and architecture checks. Store only client registration in .codex, .agents and .gemini at the root alongside the existing .cursor, .github and .claude settings. Grok can use the existing compatible registrations. Keep client permissions and trust local.

Git pre-commit provides a common commit path after per-clone installation. Tests exercise representative input and output contracts without requiring an editor or a subscription. A client without native events can use the same scripts and Git checks. Repo configuration alone cannot grant workspace trust or guarantee coverage of arbitrary shell edits.
