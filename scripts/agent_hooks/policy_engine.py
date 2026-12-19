"""Default deny. Client arguments are data, never interpreted as permission."""

import hashlib
import json
import re
from pathlib import Path

from .bash_guard import read_command
from .protect_files import inspect_target

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "scripts/agent_hooks/config"


def load(name):
    return json.loads((CONFIG / (name + ".json")).read_text(encoding="utf-8"))


def digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def one(obj, *keys):
    values = [obj[key] for key in keys if key in obj]
    if len(values) != 1 or values[0] in (None, ""):
        raise ValueError
    return values[0]


def unpack(event):
    call = event.get("toolCall", {})
    if call and any(
        k in event
        for k in (
            "tool_name",
            "toolName",
            "agent_action_name",
            "tool",
            "tool_input",
            "toolArgs",
            "args",
        )
    ):
        raise ValueError
    if call:
        return call["name"].lower(), call["args"]
    name = one(event, "tool_name", "toolName", "agent_action_name", "tool")
    args = one(event, "tool_input", "toolInput", "toolArgs", "tool_info", "args")
    if isinstance(args, str):
        args = json.loads(args)
    return name.lower(), args


def scope_key(client, event):
    # Keep credentials and raw session IDs out of the journal.
    session = [
        event.get(k)
        for k in (
            "session_id",
            "sessionId",
            "conversation_id",
            "conversationId",
            "trajectory_id",
            "agent_id",
            "agentId",
            "subagent_id",
        )
    ]
    return digest([client, session])


def patch_targets(text):
    lines = text.splitlines()
    if not lines or lines[0] != "*** Begin Patch" or lines[-1] != "*** End Patch":
        raise ValueError
    changes = []
    added = False
    for line in lines[1:-1]:
        if line.startswith("***"):
            match = re.fullmatch(r"\*\*\* (Add|Update) File: (.+)", line)
            if not match or (changes and not added):
                raise ValueError
            changes.append(("create" if match[1] == "Add" else "edit", match[2]))
            added = False
        elif line.startswith("+") and line[1:].strip():
            added = True
    if not changes or not added:
        raise ValueError
    return changes


def targets(kind, args, config):
    if not isinstance(args, dict):
        raise ValueError
    if kind == "shell":
        if set(args) - {
            "command",
            "CommandLine",
            "command_line",
            "cmd",
            "cwd",
            "working_directory",
            "description",
            "timeout",
            "timeout_ms",
            "WaitMsBeforeAsync",
        }:
            raise ValueError
        cmd = one(args, "command", "CommandLine", "command_line", "cmd")
        if cmd == "python3 -IB scripts/test_agent_hooks.py":
            return "offline-tests", [("read", "scripts/test_agent_hooks.py")]
        label, path = read_command(cmd, config["commands"])
        return label, [("read", path)]
    if kind == "patch":
        if set(args) - {"command", "input", "patch", "patchText", "explanation"}:
            raise ValueError
        return "patch", patch_targets(
            one(args, "command", "patch", "patchText", "input")
        )
    keys = {
        "file_path",
        "path",
        "filePath",
        "TargetFile",
        "AbsolutePath",
        "target_file",
        "targetFile",
    }
    options = {
        "read": {
            "offset",
            "limit",
            "start_line",
            "end_line",
            "StartLine",
            "EndLine",
            "pages",
        },
        "create": {
            "content",
            "file_text",
            "fileContent",
            "CodeContent",
            "text",
            "contents",
        },
        "edit": {
            "old_string",
            "oldString",
            "old_str",
            "TargetContent",
            "oldText",
            "new_string",
            "newString",
            "new_str",
            "ReplacementContent",
            "newText",
            "replace_all",
            "replaceAll",
            "StartLine",
            "EndLine",
            "AllowMultiple",
        },
    }
    if (
        set(args)
        - keys
        - options["create" if kind == "write" else kind]
        - {"description", "Description", "Overwrite"}
    ):
        raise ValueError
    if args.get("Overwrite") or args.get("AllowMultiple"):
        raise ValueError
    path = one(
        args,
        "file_path",
        "path",
        "filePath",
        "TargetFile",
        "AbsolutePath",
        "target_file",
        "targetFile",
    )
    if kind == "read":
        return "read", [("read", path)]
    if kind in {"create", "write"}:
        value = one(
            args,
            "content",
            "file_text",
            "fileContent",
            "CodeContent",
            "text",
            "contents",
        )
        mode = "create"  # A full-file write can never overwrite an existing file.
    elif kind == "edit":
        old = one(
            args, "old_string", "oldString", "old_str", "TargetContent", "oldText"
        )
        if (
            not isinstance(old, str)
            or not old
            or args.get("replace_all")
            or args.get("replaceAll")
        ):
            raise ValueError
        value = one(
            args, "new_string", "newString", "new_str", "ReplacementContent", "newText"
        )
        mode = "edit"
    else:
        raise ValueError
    if not isinstance(value, str) or not value.strip():
        raise ValueError
    return mode, [(mode, path)]


def proposal(client, event, root=ROOT):
    config = load("policies")
    if config["default"] != "deny":
        raise ValueError
    if any(
        event.get(key)
        for key in (
            "agent_id",
            "agentId",
            "subagent_id",
            "parent_tool_use_id",
            "parentToolUseId",
            "is_subagent",
            "subagentId",
        )
    ):
        raise ValueError
    if not any(
        isinstance(event.get(key), str) and event[key].strip()
        for key in (
            "session_id",
            "sessionId",
            "conversation_id",
            "conversationId",
            "trajectory_id",
        )
    ):
        raise ValueError
    name, args = unpack(event)
    kinds = [k for k, aliases in load("permissions").items() if name in aliases]
    if len(kinds) != 1:
        raise ValueError
    for obj in (event, args):
        for key in ("cwd", "working_directory", "workdir", "Cwd"):
            if key in obj and obj[key] not in (".", str(root)):
                raise ValueError
    label, changes = targets(kinds[0], args, config)
    rules = load("protected_paths")
    files, stamps, maintenance = [], [], False
    for mode, path in changes:
        rel, stamp, control = inspect_target(root, path, mode, rules)
        if rel.casefold() in [f.casefold() for f in files]:
            raise ValueError
        files.append(rel)
        stamps.append(stamp)
        maintenance |= control
    key = scope_key(client, event)
    return {
        "digest": digest([str(root), key, name, args, stamps]),
        "session": key,
        "identity": digest([name, args]),
        "client": client,
        "operation": label,
        "paths": [digest(p) for p in files],
        "maintenance": maintenance,
        "memory": any(p.startswith("docs/memory/") for p in files),
    }
