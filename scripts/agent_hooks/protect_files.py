"""Lexical checks precede metadata lookup. No proposed target is opened here."""

import re
import stat
from pathlib import Path


def under(path, prefix):
    return path == prefix or path.startswith(prefix + "/")


def local_path(root: Path, raw: str) -> str:
    if not isinstance(raw, str) or not raw or "\\" in raw or ":" in raw:
        raise ValueError
    if "\x00" in raw or ".." in raw.split("/"):
        raise ValueError
    if raw.startswith("/"):
        raw = Path(raw).relative_to(root).as_posix()
    if not re.fullmatch(r"[\w. /()-]+", raw) or len(raw) > 512:
        raise ValueError
    for part in raw.split("/"):
        if part in {"", ".", ".."} or part != part.strip() or part.endswith("."):
            raise ValueError
    return raw


def inspect_target(root, raw, mode, config):
    rel = local_path(root, raw)
    name = rel.casefold()
    parts = name.split("/")
    if any(under(name, p) for p in config["private_dirs"]):
        raise ValueError
    for part in parts:
        if (
            part in config["private_dirs"]
            or part.startswith((".git", ".env", ".netrc"))
            or part.endswith(tuple(config["private_suffixes"]))
            or re.search(
                r"(\.sqlite3?|\.db)(?:-|$)|credential|secret|id_rsa|id_ed25519|production",
                part,
            )
        ):
            raise ValueError
    if name.startswith("docs/guardrails/runtime") or name.endswith("/integrity.json"):
        raise ValueError
    protected = (
        any(under(name, p) for p in config["control_roots"])
        or name in {p.casefold() for p in config["control_files"]}
        or name.startswith((".vscode/", ".idea/"))
        or parts[-1] in {"agents.md", "claude.md", "gemini.md"}
    )
    path = root
    meta = None
    for i, component in enumerate(rel.split("/")):
        path = path / component
        try:
            meta = path.lstat()
        except FileNotFoundError:
            if i != len(parts) - 1:
                raise ValueError from None
            meta = None
            break
        if stat.S_ISLNK(meta.st_mode) or getattr(meta, "st_file_attributes", 0) & 1024:
            raise ValueError
        if i < len(parts) - 1 and not stat.S_ISDIR(meta.st_mode):
            raise ValueError
    if meta and (not stat.S_ISREG(meta.st_mode) or meta.st_nlink != 1):
        raise ValueError
    if (mode == "create") != (meta is None):
        raise ValueError
    if mode != "read":
        if any(under(name, p) for p in config["generated"]) or name.endswith(
            (".lock", "lock.yaml", "lock.json")
        ):
            raise ValueError
        if "migrations" in parts and meta:
            raise ValueError
    stamp = (
        None
        if not meta
        else [
            meta.st_dev,
            meta.st_ino,
            meta.st_size,
            meta.st_mtime_ns,
            meta.st_ctime_ns,
        ]
    )
    return rel, stamp, protected and mode != "read"
