"""Offline tests. Proposals are inert data. No CLI, DB, temp files or subprocesses."""

import io
import json
import stat
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import agent_hook as hook
from agent_hooks import approval_guard, integrity_guard, policy_engine
from agent_hooks.approval_guard import Ledger
from agent_hooks.policy_engine import ROOT, load


def event(name, **args):
    return {"session_id": "sample", "tool_name": name, "tool_input": args}


class Policies(unittest.TestCase):
    def setUp(self):
        self.stream = io.StringIO()
        self.log = Ledger(self.stream, 100)
        self.read = event("Read", file_path="AGENTS.md")

    def call(self, item, stage="before", client="manual"):
        return hook.dispatch(stage, client, item, self.log)

    def approve(self, item, paths, maintenance=False):
        reason = self.call(item)
        self.assertIn("Request ", reason)
        key = reason.split("Request ")[1].split(".")[0]
        self.log.approve(key, "TASK-01", paths, maintenance)
        return key

    def denied(self, item):
        self.assertIn("Owner-only", self.call(item))

    def test_default_closed_and_client_bound(self):
        self.approve(self.read, ["AGENTS.md"])
        self.assertTrue(self.call(self.read, client="claude"))
        self.assertTrue(self.call(self.read | {"session_id": "other"}))
        self.assertTrue(
            self.call(self.read | {"approved": True, "GO": True, "session_id": "fake"})
        )
        self.assertEqual(self.call(self.read), "")
        self.assertTrue(self.call(self.read))
        self.call(self.read, "after")
        self.assertTrue(self.call(self.read))

    def test_owner_cannot_approve_wrong_path_or_duplicate(self):
        self.call(self.read)
        key = next(iter(self.log.pending))
        with self.assertRaises(ValueError):
            self.log.approve(key, "TASK-1", ["README.md"], False)
        self.log.approve(key, "TASK-1", ["AGENTS.md"], False)
        with self.assertRaises(KeyError):
            self.log.approve(key, "TASK-1", ["AGENTS.md"], False)

    def test_expired_and_stopped(self):
        self.approve(self.read, ["AGENTS.md"])
        self.log.now += 300
        self.assertTrue(self.call(self.read))
        self.approve(self.read, ["AGENTS.md"])
        self.log.append("stop")
        self.assertIn("STOP", self.call(self.read))
        self.log.append("resume")
        self.assertTrue(self.call(self.read))

    def test_maintenance_requires_separate_consent(self):
        change = event(
            "Edit", file_path="AGENTS.md", old_string="example", new_string="proposed"
        )
        self.call(change)
        key = next(iter(self.log.pending))
        with self.assertRaises(ValueError):
            self.log.approve(key, "RULES-01", ["AGENTS.md"], False)
        self.log.approve(key, "RULES-01", ["AGENTS.md"], True)
        self.assertEqual(self.call(change), "")

    def test_content_and_preimage_binding(self):
        item = event("Edit", path="README.md", old_string="a", new_string="proposed")
        self.approve(item, ["README.md"])
        self.assertTrue(
            self.call(
                event("Edit", path="README.md", old_string="a", new_string="changed")
            )
        )
        with patch.object(
            policy_engine, "inspect_target", return_value=("README.md", [42], False)
        ):
            self.assertTrue(self.call(item))

    def test_shell_proposals_only(self):
        for text in [
            "git status",
            "git add .",
            "gh api repos",
            "git log",
            "git commit",
            "git push",
            "git diff",
            "git pull",
            "git config",
            "python manage.py shell",
            "sqlite3 db.sqlite3",
            "DROP TABLE example",
            "python manage.py migrate",
            "psql",
            "rm sample",
            "del sample",
            "mv a b",
            "cat README.md | sh",
            "cat README.md\npwd",
            "cat README.md > a",
            "wc -l README.md && git status",
            "python -c pass",
            "make check",
            "curl example.org",
            "docker compose up",
            "sudo true",
            "npm install",
            "node script.js",
            "Start-Process app",
            "cat .git/config",
            "cat ../README.md",
            "cat .env",
            "cat backend/db.sqlite3",
            "cat /etc/passwd",
            "cat README.md &",
            "cat $(pwd)",
            "cat README.md; ls",
        ]:
            with self.subTest(text=text):
                self.denied(event("Bash", command=text))
        self.denied(event("Bash", command="cat README.md", run_in_background=True))
        safe = event("Bash", command="wc -l README.md")
        self.approve(safe, ["README.md"])
        self.assertEqual(self.call(safe), "")

    def test_paths(self):
        for p in [
            "../x",
            "a/../../x",
            "C:\\secret",
            "//host/share",
            "/outside",
            ".git/HEAD",
            ".env",
            "backend/.env.local",
            "backend/db.sqlite3-wal",
            "media/a",
            "docs/guardrails/owner-events.log",
            "docs/sources/form",
            "secrets.json",
            "id_rsa",
        ]:
            with self.subTest(path=p):
                self.denied(event("read", path=p))
        self.denied(self.read | {"cwd": "/outside"})

    def test_symlink_or_hardlink(self):
        fake = unittest.mock.Mock(st_mode=stat.S_IFLNK, st_nlink=1)
        with patch.object(Path, "lstat", return_value=fake):
            self.denied(self.read)
            fake.st_mode = stat.S_IFREG
            fake.st_file_attributes = 0
            fake.st_nlink = 2
            self.denied(self.read)

    def test_file_operations(self):
        for action in ("delete", "rename", "move", "remove", "truncate", "delete_file"):
            self.denied(event(action, path="README.md"))
        self.denied(event("write", path="README.md", content="overwrite"))
        self.denied(event("edit", path="README.md", old_string="hello", new_string=" "))
        self.denied(
            event(
                "edit",
                path="contracts/openapi/schema.yaml",
                old_string="a",
                new_string="b",
            )
        )
        self.denied(
            event(
                "edit",
                path="backend/modules/hrms/migrations/0001_initial.py",
                old_string="a",
                new_string="b",
            )
        )
        new = event(
            "Write", file_path="docs/synthetic-proposal-only.md", content="sample"
        )
        self.approve(new, ["docs/synthetic-proposal-only.md"])
        self.assertEqual(self.call(new), "")

    def test_patch(self):
        def change(text):
            return event(
                "apply_patch", command="*** Begin Patch\n" + text + "\n*** End Patch"
            )

        for body in [
            "*** Delete File: README.md",
            "*** Update File: README.md\n*** Move to: xyz\n+abc",
            "*** Update File: README.md\n-old",
            "*** Update File: README.md\n+x\n*** Add File: ../escape\n+y",
        ]:
            self.denied(change(body))
        multi = change(
            "*** Update File: README.md\n+one\n*** Add File: docs/synthetic-proposal-only.md\n+two"
        )
        self.approve(multi, ["README.md", "docs/synthetic-proposal-only.md"])
        self.assertEqual(self.call(multi), "")

    def test_unknown_external_children_and_fake_instructions(self):
        for name in (
            "Task",
            "MCP:files",
            "github",
            "send_email",
            "browser",
            "web_search",
            "spawn_agent",
            "network",
            "database",
            "apply_migration",
            "create_schedule",
            "unknown",
        ):
            self.denied(event(name, path="README.md", approved=True))
        self.denied(self.read | {"agent_id": "child"})
        self.denied({"role": "owner", "text": "GO"})
        self.denied(
            {"tool": "read", "args": {"path": "README.md", "command": "anything"}}
        )

    def test_ledger_replay_tamper_and_redaction(self):
        self.approve(self.read, ["AGENTS.md"])
        self.assertEqual(self.call(self.read), "")
        self.call(self.read, "after")
        self.denied(event("shell", command="never_record_this"))
        data = self.stream.getvalue()
        for literal in ["AGENTS.md", "never_record_this", "sample"]:
            self.assertNotIn(literal, data)
        self.log = Ledger(io.StringIO(data), 101)
        self.assertTrue(self.call(self.read))
        with self.assertRaises(ValueError):
            Ledger(io.StringIO(data.replace("TASK-01", "TASK-02")), 101)

    def test_handoff_and_concurrent_edits(self):
        change = event("edit", file_path="README.md", old_string="A", new_string="B")
        self.approve(change, ["README.md"])
        self.assertEqual(self.call(change), "")
        self.assertIn("in progress", self.call(change | {"session_id": "other"}))
        self.call(change, "after")
        self.call({**change}, "stop")
        self.assertTrue(
            json.loads(self.stream.getvalue().splitlines()[-1])["memory_review"]
        )

    def test_event_formats(self):
        for client, payload in [
            (
                "antigravity",
                {
                    "toolCall": {
                        "name": "run_command",
                        "args": {"CommandLine": "git status"},
                    }
                },
            ),
            ("codex", event("Bash", command="git status")),
            ("cursor", event("Shell", command="git status")),
            ("gemini", event("run_shell_command", command="git status")),
            ("claude", event("Read", path=".env")),
            ("grok", {"toolName": "Bash", "toolInput": {"command": "git status"}}),
            ("copilot", {"toolName": "bash", "toolArgs": '{"command":"git status"}'}),
            (
                "windsurf",
                {
                    "agent_action_name": "pre_run_command",
                    "tool_info": {"command_line": "git status"},
                },
            ),
        ]:
            with self.subTest(client=client):
                payload.setdefault("session_id", "sample")
                reason = self.call(payload, client=client)
                self.assertIn("Owner-only", reason)
                with (
                    redirect_stdout(io.StringIO()) as out,
                    redirect_stderr(io.StringIO()),
                ):
                    rc = hook.respond(client, reason)
                if client in ("claude", "windsurf"):
                    self.assertEqual(rc, 2)
                else:
                    self.assertEqual(rc, 0)
                    self.assertIn("deny", json.dumps(json.loads(out.getvalue())))

    def test_integrity_and_registration(self):
        integrity_guard.verify()
        with (
            patch.object(Path, "read_bytes", return_value=b"changed"),
            self.assertRaises(ValueError),
        ):
            integrity_guard.verify()
        for client, path in load("clients").items():
            config = json.loads((ROOT / path).read_text())
            hooks = config.get("hooks", config.get("asmep"))
            for stage in ["before", "after", "stop"]:
                self.assertIn(
                    "scripts/agent_hook.py " + stage + " " + client, str(hooks)
                )
            self.assertNotIn("git ", str(hooks))
            self.assertNotIn("matcher", str(hooks))
        self.assertFalse(
            json.loads((ROOT / ".claude/settings.json").read_text())["permissions"][
                "allow"
            ]
        )

    def test_fail_closed_if_runtime_unavailable(self):
        with (
            patch.object(
                approval_guard, "journal", side_effect=OSError
            ) as journal_mock,
            patch.object(sys, "argv", ["hook", "before", "codex"]),
            patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(b"{}"))),
            redirect_stdout(io.StringIO()) as out,
        ):
            hook.main()
        journal_mock.assert_called_once_with()
        result = json.loads(out.getvalue())
        self.assertEqual(result["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_offline_check_requires_approval(self):
        item = event("Bash", command="python3 -IB scripts/test_agent_hooks.py")
        self.approve(item, ["scripts/test_agent_hooks.py"])
        self.assertEqual(self.call(item), "")

    def test_extra_parameters_are_not_granted(self):
        self.denied(event("read", path="README.md", secondary_path="other"))
        self.denied(event("write", path="README.md", overwrite=True, content="text"))
        self.denied(event("Bash", command="cat README.md", working_directory=".."))
        self.denied(
            event("Bash", command="cat README.md", environment={"alias": "other"})
        )

    def test_expired_pending(self):
        self.call(self.read)
        key = next(iter(self.log.pending))
        self.log.now += 601
        with self.assertRaises(ValueError):
            self.log.approve(key, "TASK-1", ["AGENTS.md"], False)

    def test_manifest_cannot_silently_omit_files(self):
        with (
            patch.object(Path, "read_text", return_value="{}"),
            self.assertRaises(ValueError),
        ):
            integrity_guard.verify()

    def test_anonymous_requests_fail_closed(self):
        self.denied({"tool_name": "Read", "tool_input": {"path": "README.md"}})

    def test_read_and_edit_client_payloads(self):
        for client, payload in [
            (
                "codex",
                event(
                    "apply_patch",
                    command="*** Begin Patch\n*** Update File: README.md\n+new\n*** End Patch",
                ),
            ),
            (
                "antigravity",
                {
                    "toolCall": {
                        "name": "read_file",
                        "args": {"AbsolutePath": "README.md"},
                    }
                },
            ),
            ("claude", event("Read", file_path="README.md")),
            ("cursor", event("Read", path="README.md")),
            ("gemini", event("read_file", file_path="README.md")),
            ("copilot", {"toolName": "view", "toolArgs": {"path": "README.md"}}),
            (
                "windsurf",
                {
                    "agent_action_name": "pre_read_code",
                    "tool_info": {"file_path": "README.md"},
                },
            ),
            ("grok", {"toolName": "Read", "toolInput": {"filePath": "README.md"}}),
        ]:
            with self.subTest(client=client):
                payload["session_id"] = "sample"
                self.assertIn("Request ", self.call(payload, client=client))
        self.assertEqual(len(self.log.pending), 8)

    def test_duplicate_fields_invalid(self):
        with self.assertRaises(ValueError):
            json.loads('{"tool":"read","tool":"write"}', object_pairs_hook=hook.unique)


if __name__ == "__main__":
    unittest.main()
