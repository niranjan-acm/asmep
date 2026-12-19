# Hook registry

These 50 controls share implementation. They are policy checks and review signals, not 50 independent native events. Client coverage depends on delivered events. The pre-event adapter is scripts/agent_hook.py. Core checks live under scripts/agent_hooks. Stop and post signals are advisory. Application-level access and OS isolation remain separate.

| ID | Control | Implementation |
|---|---|---|
| HK-001 | First eligible event | Verify policy on every request and note first session |
| HK-002 | Pre-execution | Hold by default before dispatch |
| HK-003 | Plan approval | Interactive owner decision linked to task ID |
| HK-004 | Scope | Bind client, supplied session, arguments and file metadata |
| HK-005 | Expiry | Check request and grant windows |
| HK-006 | Emergency stop | Owner latch and invalidation |
| HK-007 | Git commands | Disallow all except explicit read grammar and offline self-test |
| HK-008 | GitHub CLI | No CLI entry |
| HK-009 | Repository metadata | Block .git and hosting configuration paths |
| HK-010 | GitHub APIs | No API tool |
| HK-011 | Indirect Git | No wrappers, pipe or shell composition |
| HK-012 | Database connection | No connector tool or arbitrary process |
| HK-013 | SQL | No SQL tool or SQL files |
| HK-014 | Database deletion | No DB mutation capability |
| HK-015 | Schema changes | No schema execution tools |
| HK-016 | Migration execution | No management command entry |
| HK-017 | Django shell | No interpreter entry other than fixed test |
| HK-018 | Database reset | No reset command |
| HK-019 | Database files | Reject known database and journal suffixes |
| HK-020 | File creation | Existing parent, absent target, nonempty approved content |
| HK-021 | File modification | Existing target and fresh fingerprint |
| HK-022 | File deletion | Deny delete events and delete patches |
| HK-023 | Folder deletion | Only regular file targets |
| HK-024 | Rename | Deny rename tools or patch directives |
| HK-025 | Move | Deny move tools and destinations |
| HK-026 | Overwrite | Reject whole-file replacement and empty replacements |
| HK-027 | Workspace | Checkout root only, reject parent paths |
| HK-028 | Links | Check each component and reject multiply linked targets |
| HK-029 | Protected files | Separate maintenance approval or deny |
| HK-030 | Secrets | Block known secret paths, never log file contents |
| HK-031 | Network | No network tools or shell transports |
| HK-032 | Packages | No installers, block lockfile edits |
| HK-033 | Elevation | No sudo, admin or flags on shell calls |
| HK-034 | Processes | Exact command grammar only |
| HK-035 | Servers | No start or stop tools |
| HK-036 | Containers | No Docker or orchestration commands |
| HK-037 | Production | Reject known production paths and external connections |
| HK-038 | Communications | No messaging or upload tools |
| HK-039 | Sub-agent creation | No spawn or delegation tool |
| HK-040 | Sub-agent inheritance | Same root policy, reject recognized child events and never share tickets |
| HK-041 | Agent tools | Require recognized tool and input shape |
| HK-042 | MCP | Reject unlisted connectors |
| HK-043 | Policy integrity | Verify checksums and require owner maintenance |
| HK-044 | Prompt injection | Treat payload as data only, authority comes from console |
| HK-045 | Concurrent edits | Serialized decisions and per-target lease |
| HK-046 | Pre-operation audit | Request, approval and start records |
| HK-047 | Post-operation audit | Record reported, error or unmatched events |
| HK-048 | Blocked operation audit | Record categories without values when journal is available |
| HK-049 | Completion | Stop records outstanding operations for owner review |
| HK-050 | Memory | Flag reported writes lacking a memory handoff |
