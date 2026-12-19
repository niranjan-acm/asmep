# Approval procedure

## Before any agent operation

The agent provides a task ID, intended client and session, exact files to read, create or edit, proposed content or diff, exact commands, risk, testing scope and memory changes. The owner reviews and gives explicit conversational GO. A GO for one plan does not apply to another. No approval is inferred from an earlier session.

## Owner console

Use the trusted WSL checkout root. Only the owner runs this command directly in a terminal.

```sh
python3 -IB scripts/owner_approval.py
```

1. After GO, an eligible tool attempt is held by denial before it executes. The agent reports the request ID and proposed operation. A hard denial has no ID and cannot be approved.
2. Enter `review`, paste the request ID and compare the client, action, file count and the exact host preview against your plan. If there is no trustworthy preview, decline. Journal fingerprints are opaque identifiers, not a readable diff.
3. Enter a non-sensitive task ID such as TASK-101 and each exact relative path in order. The console asks for `GO <id>` or, for policy changes, `MAINTENANCE <id>`. Keep this terminal outside the agent's control.
4. Tell the agent to retry the identical operation once. Requests expire after ten minutes. Approval expires after five minutes. The host must supply a session or conversation identifier. A different tool, session, argument, target metadata or content requires a new decision. Approval is consumed before execution even when the tool itself fails.
5. A concurrent target stays reserved until a corresponding post event or five minutes. A missing post event is unresolved. Confirm outcomes manually before resuming.

For emergency suspension, enter `STOP` in the same console. Use `RESUME` to reopen review. Both invalidate outstanding tickets. A chat STOP also means the agent must immediately cease further work. The hook cannot interrupt an already running external program.

## Operational limits

- No secret or password is requested. Owner identity depends on trusted terminal and filesystem separation. An interactive terminal check does not authenticate a human. G9 must separate OS accounts, keys and enforcement state.
- The journal lives at docs/guardrails/owner-events.log. Records are chained, appended under an exclusive POSIX lock and stored locally with restrictive permissions. No raw argument values are journaled. The chain can detect changed rows but cannot prove that an entire file or its tail has not been replaced.
- Maintenance changes to a fingerprinted file close subsequent requests. The owner reviews the new trusted baseline and refreshes docs/guardrails/integrity.json manually using SHA-256 of exact file bytes. Never let the agent auto-accept drift.
- No hooks are authorized to execute an input command. A passing hook returns a decision to the host. If the host lacks working pre-tool interception, leave tools disabled.
