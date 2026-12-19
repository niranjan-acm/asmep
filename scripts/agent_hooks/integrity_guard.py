"""Detect drift. An owner-controlled external trust anchor is part of G9."""

import hashlib
import json
import stat

from .policy_engine import ROOT


def verify():
    manifest = ROOT / "docs/guardrails/integrity.json"
    for path in (ROOT / "docs", manifest.parent, manifest):
        if path.is_symlink():
            raise ValueError
    entries = json.loads(manifest.read_text(encoding="utf-8"))
    required = {
        "AGENTS.md",
        "CLAUDE.md",
        "GEMINI.md",
        ".aider.conf.yml",
        "backend/AGENTS.md",
        "frontend/AGENTS.md",
        "ai-service/AGENTS.md",
        "scripts/agent_hook.py",
        "scripts/test_agent_hooks.py",
        "scripts/owner_approval.py",
        ".codex/hooks.json",
        ".agents/hooks.json",
        ".gemini/settings.json",
        ".claude/settings.json",
        ".cursor/hooks.json",
        ".windsurf/hooks.json",
        ".github/hooks/asmep.json",
        "docs/guardrails/MANDATORY-RULES.md",
        "docs/guardrails/APPROVAL-POLICY.md",
        *(
            "scripts/agent_hooks/" + name + ".py"
            for name in [
                "policy_engine",
                "integrity_guard",
                "approval_guard",
                "protect_files",
                "bash_guard",
                "format_on_edit",
                "arch_check",
            ]
        ),
        *(
            "scripts/agent_hooks/config/" + name + ".json"
            for name in ["policies", "permissions", "clients", "protected_paths"]
        ),
    }
    required.update(
        [
            ".claude/commands/new-module.md",
            ".claude/commands/review.md",
            ".claude/agents/architecture-reviewer.md",
            ".github/copilot-instructions.md",
            ".windsurf/rules/project.md",
            ".cursor/rules/00-project.mdc",
            ".cursor/rules/frontend.mdc",
            ".cursor/rules/backend.mdc",
            ".cursor/rules/ai-service.mdc",
            ".github/instructions/frontend.instructions.md",
            ".github/instructions/backend.instructions.md",
            ".github/instructions/ai-service.instructions.md",
        ]
    )
    if set(entries) != required:
        raise ValueError
    for rel, expected in entries.items():
        path = ROOT
        for part in rel.split("/"):
            if part in {"", ".", "..", ".git"} or "\\" in part or ":" in part:
                raise ValueError
            path = path / part
            if path.is_symlink():
                raise ValueError
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise ValueError
        if hashlib.sha256(path.read_bytes()).hexdigest() != expected:
            raise ValueError
