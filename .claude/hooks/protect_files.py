#!/usr/bin/env python3
"""PreToolUse: block edits to files agents must never hand-edit. Exit 2 = block, stderr goes to Claude."""
import fnmatch
import json
import os
import sys

data = json.load(sys.stdin)
path = (data.get("tool_input") or {}).get("file_path", "")
rel = os.path.relpath(path, os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())) if path else ""

RULES = [
    (".env", "Secrets file. Edit .env.example instead."),
    ("contracts/openapi/schema.yaml", "Generated. Run `make schema`."),
    ("frontend/packages/api-client/src/generated/*", "Generated. Run `pnpm gen:api`."),
    ("*.lock", "Lockfiles are managed by the package manager."),
]
for pattern, why in RULES:
    if fnmatch.fnmatch(rel, pattern):
        print(f"BLOCKED: {rel}. {why}", file=sys.stderr)
        sys.exit(2)

# Existing migrations are immutable; creating NEW ones is fine.
if "/migrations/0" in rel and os.path.exists(path):
    print(f"BLOCKED: {rel} is an existing migration. Create a new migration instead.", file=sys.stderr)
    sys.exit(2)
sys.exit(0)
