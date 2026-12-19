"""ASMEP project hook dispatcher. No tool arguments are executed."""

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
CLIENTS = (
    "codex",
    "claude",
    "cursor",
    "grok",
    "antigravity",
    "gemini",
    "copilot",
    "windsurf",
    "manual",
)


def respond(client, reason):
    if not reason:
        if client == "cursor":
            print(json.dumps({"permission": "allow"}))
        elif client in {"antigravity", "gemini"}:
            print(json.dumps({"decision": "allow"}))
        return 0
    if client == "cursor":
        result = {"permission": "deny", "user_message": reason, "agent_message": reason}
    elif client in {"antigravity", "gemini", "grok"}:
        result = {"decision": "deny", "reason": reason}
    elif client == "copilot":
        result = {"permissionDecision": "deny", "permissionDecisionReason": reason}
    elif client == "codex":
        result = {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "permissionDecision": "deny",
                "permissionDecisionReason": reason,
            }
        }
    else:
        print(reason, file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


def dispatch(stage, client, event, log):
    from agent_hooks.policy_engine import digest, proposal, scope_key, unpack

    if stage == "before":
        try:
            op = proposal(client, event)
        except (KeyError, TypeError, ValueError, AttributeError, OSError):
            return log.blocked(
                client, "Owner-only, unsafe, unsupported or out-of-scope operation"
            )
        return log.request(op)
    session = scope_key(client, event)
    if stage == "stop":
        log.handoff(client, session)
    elif stage == "after":
        try:
            name, args = unpack(event)
            outcome = (
                "error" if event.get("error") or event.get("is_error") else "reported"
            )
            log.finish(client, session, digest([name, args]), outcome)
        except (TypeError, KeyError, ValueError, AttributeError):
            log.append("unmatched_post", client=client)
    return ""


def unique(fields):
    result = {}
    for key, value in fields:
        if key in result:
            raise ValueError
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["before", "after", "stop", "boundaries"])
    parser.add_argument("client", choices=CLIENTS, nargs="?", default="manual")
    opt = parser.parse_args()
    if opt.stage == "boundaries":
        # Existing owner-initiated pre-commit check. Never registered as an agent event.
        from agent_hooks.arch_check import boundaries

        os.environ["PATH"] = (
            str(ROOT / "backend/.venv/bin") + os.pathsep + os.environ.get("PATH", "")
        )
        return boundaries(ROOT)
    client = "grok" if os.environ.get("GROK_HOOK_EVENT") else opt.client
    try:
        from agent_hooks.integrity_guard import verify
        from agent_hooks.approval_guard import journal
        from agent_hooks.policy_engine import load

        verify()
        limit = load("policies")["max_bytes"]
        raw = sys.stdin.buffer.read(limit + 1)
        with journal() as log:
            try:
                if len(raw) > limit:
                    raise ValueError
                event = json.loads(raw, object_pairs_hook=unique)
                if not isinstance(event, dict):
                    raise ValueError
                reason = dispatch(opt.stage, client, event, log)
            except Exception:
                reason = log.blocked(client, "Invalid event")
    except Exception:
        reason = "Policy integrity, runtime or journal unavailable. Stop and contact the owner."
    return respond(client, reason) if opt.stage == "before" else int(bool(reason))


if __name__ == "__main__":
    sys.exit(main())
