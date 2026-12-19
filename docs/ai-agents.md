# ASMEP client setup

Before doing anything, follow the [root restrictions](../AGENTS.md). The [owner guide](guardrails/README.md) describes permission and incident handling. Earlier setup instructions allowing automatic checks are superseded. The owner personally manages version control, clone setup and application tests.

## Trusted deployment by the owner

Use a trusted WSL/Linux checkout. Open the repository root. The registered command uses python3 -IB and a relative runner. Require the host to execute hooks in that root. Review the hook configuration before trusting it. Reload the workspace and verify the host can actually deny a harmless, unapproved operation before enabling tools. Never approve a request that lacks a trustworthy preview.

| Client | Entry | Coverage |
|---|---|---|
| Codex | .codex/hooks.json | PreToolUse, PostToolUse and Stop for supported local tools |
| Claude Code | .claude/settings.json | PreToolUse, PostToolUse and Stop. No command allowlist |
| Antigravity | .agents/hooks.json | Shared tool events and Stop |
| Cursor | .cursor/hooks.json | preToolUse, postToolUse and stop |
| Grok | Compatible Cursor or Claude registrations | Terminal payload adaptation when GROK_HOOK_EVENT is provided. Check for duplicate event registration manually |
| Gemini CLI | .gemini/settings.json | BeforeTool, AfterTool and AfterAgent |
| Copilot | .github/hooks/asmep.json | Supported preToolUse, postToolUse and sessionEnd events |
| Windsurf | .windsurf/hooks.json | Available read, write, command and MCP events and response signal |
| Aider | .aider.conf.yml | Automatic Git, lint and tests disabled. No guaranteed native interception. Use discussion only |
| Other clients | AGENTS.md | Discussion only until enforcement is verified |

Host trust, terminal identity, plugin operations, internal retrieval, automatic context loading, direct filesystem access and fail-open host behavior cannot be controlled by repository scripts alone. Some clients can run shell commands without sending an interceptable event. Do not enable those clients for autonomous execution. Windows-native clients need a compatible trusted WSL hook environment. POSIX locking is mandatory. Native Windows execution without it returns a denial where supported.

An eligible operation requires a reviewed plan, GO and an exact one-use ticket from the [owner console](guardrails/APPROVAL-POLICY.md). No client may ask another agent to work around a denial. The architecture checker and the existing Git commit workflow are reserved for owner-initiated use. The hook runner does not execute proposed commands, auto-format files or launch a stop-time linter.

Use the shared service guides after authorization. Keep memory entries minimal and approved. The [control register](guardrails/HOOK-REGISTRY.md) explains checks and remaining limits.

## Response style

Apply these rules to every agent and sub-agent, including progress updates, explanations, discussions and code examples.

- Use Hinglish in chat. Mix Hindi and English naturally.
- Use English for all repository content, including code, comments, file names and documentation. Write code examples in English too.
- Lead with the answer. Use simple words and skip unnecessary background or repetition.
- Keep paragraphs short. Leave space between sections and use bullets or tables when they make details easier to scan.
- Avoid em dashes in all output. Use commas or periods in prose.

See the [shared agent instructions](../AGENTS.md#response-style).
