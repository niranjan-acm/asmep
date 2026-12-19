# Operation matrix

| Operation | Agent policy | Enforcement |
|---|---|---|
| Planning from supplied context | Allowed | No tool call |
| Single ordinary local file read | GO plus ticket | Known native read with exact path or literal cat / wc -l on one safe path |
| New nonempty file in existing directory | GO plus ticket | Native create or patch add |
| Existing file changes | GO plus ticket | Targeted nonempty replacement or explicit update patch with added content |
| Guardrail configuration edits | Separate maintenance review | Maintenance ticket plus trusted baseline review |
| Memory | GO plus ticket | Same checks as other edits, recorded in handoff |
| Offline guardrail tests | GO plus ticket | Only the exact command python3 -IB scripts/test_agent_hooks.py |
| Git, GitHub, metadata, DB, deletion, moves, existing migrations, generated outputs, secrets, production | Owner only | No eligible ticket |
| Shell wrappers, pipes, scripts, interpreters, installs, servers, network, MCP, uploads, background work, delegation | Owner only in v1 | Closed tool list and exact shell grammar |
| OS rights, workspace trust and credentials | Owner only | Outside G1–G8 |

A broad GO never enables a forbidden operation. If a client sends only whole-file rewrites, unknown arguments or unrecognized paths, ask the owner to handle the change. Native filesystem content is not executed or analyzed for semantics by this policy.
