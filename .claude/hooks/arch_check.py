#!/usr/bin/env python3
"""Stop hook: before Claude finishes, verify module boundaries still hold."""
import json
import os
import shutil
import subprocess
import sys

data = json.load(sys.stdin)
if data.get("stop_hook_active") or not shutil.which("lint-imports"):
    sys.exit(0)  # avoid loops; skip if tooling is not installed
backend = os.path.join(os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd()), "backend")
res = subprocess.run(["lint-imports"], cwd=backend, capture_output=True, text=True)
if res.returncode != 0:
    print("Architecture boundaries broken (import-linter). Fix before finishing:\n" + res.stdout[-1500:], file=sys.stderr)
    sys.exit(2)
sys.exit(0)
