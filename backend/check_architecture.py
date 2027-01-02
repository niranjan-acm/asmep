"""Check module boundaries without importing Django or executing application code."""

import ast
from collections.abc import Iterator
from configparser import ConfigParser
from importlib.util import resolve_name
from pathlib import Path

ROOT = Path(__file__).parent
LOADERS = {"import_string", "import_module", "__import__"}
DISCIPLINES = {"architecture", "electrical", "structural", "mechanical", "plumbing"}
CALLBACKS = {
    "ROLE_SCOPE_VALIDATOR": "valid_scope",
    "ROLE_SCOPE_LABELS": "scope_labels",
    "ACCOUNT_EMPLOYEE_CODE": "employee_code",
    "ACCOUNT_EMPLOYEE_LINK": "link_account",
    "ACCOUNT_EMPLOYEE_OPTIONS": "account_employees",
}


def forbidden(path: Path, target: str) -> bool:
    parts = target.split(".")
    if parts[0] != "modules":
        return False
    if path.parts[0] == "kernel" or len(parts) < 2 or parts[1] != path.parts[1]:
        return True
    return (
        parts[1] == "disciplines"
        and len(path.parts) > 3
        and path.parts[2] in DISCIPLINES
        and len(parts) > 2
        and parts[2] in DISCIPLINES
        and parts[2] != path.parts[2]
    )


def violations(path: Path, source: str) -> Iterator[str]:
    tree = ast.parse(source, filename=str(path))
    package = ".".join(path.parent.parts)
    loaders = LOADERS.copy()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for alias in node.names:
                if alias.name in LOADERS and alias.asname:
                    loaders.add(alias.asname)

    for node in ast.walk(tree):
        targets = []
        if isinstance(node, ast.Import):
            targets = [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            base = resolve_name("." * node.level + (node.module or ""), package)
            targets = [f"{base}.{alias.name}" for alias in node.names]
        elif isinstance(node, ast.Call):
            func = node.func
            name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", None)
            if name not in loaders:
                continue
            args = [kw.value for kw in node.keywords if kw.arg in {"name", "dotted_path"}]
            arg = next(iter(node.args or args), None)
            if isinstance(arg, ast.Constant) and isinstance(arg.value, str) and not arg.value.startswith("."):
                targets = [arg.value]
            elif (
                path.parts[0] == "kernel"
                and isinstance(arg, ast.Attribute)
                and isinstance(arg.value, ast.Name)
                and arg.value.id == "settings"
                and arg.attr in CALLBACKS
            ):
                continue
            else:
                yield f"{path}:{node.lineno}: unresolved dynamic import. Use a kernel contract."
        for target in targets:
            if forbidden(path, target):
                yield f"{path}:{node.lineno}: forbidden import {target}. Use a kernel contract or event."


def check_config(source: str) -> Iterator[str]:
    config = ConfigParser(interpolation=None)
    config.read_string(source)
    for section in config.sections():
        for key in ("ignore_imports", "ignored_imports"):
            if config.has_option(section, key):
                yield f".importlinter: {section} must not use {key}"


def check_callbacks(source: str) -> Iterator[str]:
    found = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in CALLBACKS:
                    found.add(target.id)
                    expected = f"config.role_scopes.{CALLBACKS[target.id]}"
                    if not isinstance(node.value, ast.Constant) or node.value.value != expected:
                        yield f"config/settings/base.py:{node.lineno}: unexpected callback for {target.id}"
    for key in sorted(CALLBACKS.keys() - found):
        yield f"config/settings/base.py: missing callback {key}"


def check() -> Iterator[str]:
    yield from check_config((ROOT / ".importlinter").read_text(encoding="utf-8"))
    yield from check_callbacks((ROOT / "config/settings/base.py").read_text(encoding="utf-8"))
    for folder in ("kernel", "modules"):
        for file in sorted((ROOT / folder).rglob("*.py")):
            if file.is_symlink():
                yield f"{file}: cannot verify symbolic link"
                continue
            yield from violations(file.relative_to(ROOT), file.read_text(encoding="utf-8"))


if __name__ == "__main__":
    errors = list(check())
    for error in errors:
        print(error)
    if errors:
        raise SystemExit(1)
    print("Architecture checks passed.")
