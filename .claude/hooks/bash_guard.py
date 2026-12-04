#!/usr/bin/env python3
"""PreToolUse(Bash): block destructive or policy-violating shell commands."""
import json
import re
import sys

cmd = (json.load(sys.stdin).get("tool_input") or {}).get("command", "")
BAD = [
    (r"git\s+push\s+.*(--force|-f\b)", "Force-push is not allowed."),
    (r"--no-verify", "Do not bypass git hooks."),
    (r"rm\s+-rf\s+(/|~|\.\.?(/|\s|$))", "Dangerous recursive delete."),
    (r"DROP\s+(DATABASE|SCHEMA|TABLE)", "Destructive SQL is not allowed from the agent."),
    (r"settings\.production", "Never run management commands against production settings."),
    (r"git\s+reset\s+--hard", "Hard reset can destroy work; ask the user."),
]
for pattern, why in BAD:
    if re.search(pattern, cmd, re.IGNORECASE):
        print(f"BLOCKED: {why}", file=sys.stderr)
        sys.exit(2)
sys.exit(0)
