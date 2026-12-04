#!/usr/bin/env python3
"""PostToolUse: auto-format what the agent just edited. Never blocks."""
import json
import os
import shutil
import subprocess
import sys

path = (json.load(sys.stdin).get("tool_input") or {}).get("file_path", "")
root = os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())
if path.endswith(".py") and shutil.which("ruff"):
    subprocess.run(["ruff", "check", "--fix", "--quiet", path], cwd=root)
    subprocess.run(["ruff", "format", "--quiet", path], cwd=root)
elif path.endswith((".ts", ".tsx", ".json", ".md")):
    prettier = os.path.join(root, "frontend", "node_modules", ".bin", "prettier")
    if os.path.exists(prettier):
        subprocess.run([prettier, "--write", "--log-level", "silent", path], cwd=root)
sys.exit(0)
