#!/usr/bin/env bash
# Standalone bootstrap for owner-created ASMEP SQLite format 1 archives.
set -euo pipefail
umask 077
command -v python3 >/dev/null || { echo "Install python3 (3.10 or newer)." >&2; exit 1; }
exec python3 -I -B - "$@" <<'PY'
"""Verify before extraction. Run only with a trusted archive and sidecar."""
import argparse
import getpass
import gzip
import hashlib
import json
import os
import shlex
import shutil
import sqlite3
import subprocess
import sys
import tarfile
from contextlib import closing, contextmanager
from pathlib import Path, PurePosixPath

DATABASE = "backend/db.sqlite3"
META = {"backup-manifest.json", "SHA256SUMS", "RESTORE-INSTRUCTIONS.md"}
REQUIRED = {
    DATABASE, "README.md", "AGENTS.md", "Makefile", "docs/memory/README.md",
    "docs/memory/WORKLOG.md", "frontend/pnpm-lock.yaml", "backend/requirements/base.txt",
    "backend/modules/hrms/templates/hrms/offers/offer_letter.docx",
    "ai-service/requirements.txt", "scripts/backup-full.py", "scripts/verify-backup.sh",
    "scripts/setup-linux.sh", "scripts/setup-backend.sh", "scripts/setup-frontend.sh",
    "scripts/setup-ai-service.sh", "scripts/verify-environment.sh", "backend/manage.py",
}
BLOCK = 1024 * 1024


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def transfer(source, dest=None):
    digest = hashlib.sha256()
    for block in iter(lambda: source.read(BLOCK), b""):
        digest.update(block)
        if dest is not None:
            dest.write(block)
    return digest.hexdigest()


def valid_name(name):
    path = PurePosixPath(name)
    check(path.parts and not path.is_absolute() and ".." not in path.parts
          and name == path.as_posix() and "\\" not in name
          and all(c.isprintable() for c in name), "Unsafe archive path.")
    check(not set(path.parts).intersection({".git", ".venv", "node_modules"}),
          "Unexpected repository or dependency directory.")
    check(not name.startswith(DATABASE + "-"), "Unexpected SQLite sidecar.")


def inspect_archive(stream, destination=None, expected=None):
    hashes, meta, layout = {}, {}, {}
    size = 0
    with gzip.GzipFile(fileobj=stream, mode="rb") as plain:
        with tarfile.open(fileobj=plain, mode="r|") as archive:
            for member in archive:
                name = member.name
                valid_name(name)
                check(name not in layout, "Duplicate archive path.")
                check(member.isdir() or member.type in (tarfile.REGTYPE, tarfile.AREGTYPE),
                      "Links and special files are not supported.")
                check(member.size >= 0 and not member.sparse, "Unsupported member size or encoding.")
                info = (member.isdir(), member.size, bool(member.mode & 0o111))
                if expected is not None:
                    check(expected.get(name) == info, "Archive changed between passes.")
                layout[name] = info
                size += member.size + 4096
                out = destination / name if destination is not None else None
                if member.isdir():
                    check(name not in META and member.size == 0, "Invalid directory.")
                    if out:
                        out.mkdir(mode=0o700, parents=True, exist_ok=True)
                    continue
                with archive.extractfile(member) as data:
                    if name in META:
                        check(member.size <= 128 * BLOCK, "Metadata too large.")
                        meta[name] = data.read()
                        if name != "SHA256SUMS":
                            hashes[name] = hashlib.sha256(meta[name]).hexdigest()
                    elif out:
                        out.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                        with out.open("xb") as handle:
                            hashes[name] = transfer(data, handle)
                            os.fchmod(handle.fileno(), 0o700 if info[2] else 0o600)
                    else:
                        hashes[name] = transfer(data)
        # Consume gzip trailers and the entire GPG stream before trusting the result.
        while plain.read(BLOCK):
            pass
    check(META <= meta.keys() and REQUIRED <= hashes.keys(), "Missing project files or metadata.")
    for name in layout:
        for parent in PurePosixPath(name).parents:
            check(str(parent) not in hashes and str(parent) not in META, "File/directory conflict.")
    checks = "".join(f"{hashes[k]}  {k}\n" for k in sorted(hashes)).encode()
    check(checks == meta["SHA256SUMS"], "Internal checksum mismatch.")
    manifest = json.loads(meta["backup-manifest.json"])
    check(manifest.get("format") == 1 and manifest.get("engine") == "sqlite"
          and manifest.get("database") == DATABASE and layout[DATABASE][1] > 0
          and manifest.get("files") == len(hashes) - 2
          and manifest.get("media_files") == sum(k.startswith("backend/media/") for k in hashes),
          "Unsupported or inconsistent backup manifest.")
    return layout, {k:v for k,v in hashes.items() if k not in META}, size, manifest


@contextmanager
def decrypt(file, secret):
    file.seek(0)
    read_fd, write_fd = os.pipe()
    try:
        with os.fdopen(write_fd, "wb") as writer:
            writer.write(secret)
        proc = subprocess.Popen(
            ["gpg", "--no-options", "--batch", "--no-tty", "--no-auto-key-retrieve",
             "--pinentry-mode", "loopback", "--no-symkey-cache", "--passphrase-fd", str(read_fd),
             "--output", "-", "--decrypt"],
            pass_fds=(read_fd,), stdin=file, stdout=subprocess.PIPE)
    finally:
        os.close(read_fd)
    with proc:
        with proc.stdout as source:
            yield source
        check(proc.wait() == 0, "GPG verification failed.")


def sqlite_check(root):
    db = root / DATABASE
    check(db.is_file() and not db.is_symlink(), "SQLite snapshot missing.")
    check(not any(db.parent.glob("db.sqlite3-*")), "SQLite sidecars exist. Use a fresh target.")
    with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as conn:
        check(conn.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
              "SQLite integrity check failed.")
    print("SQLite integrity OK.", flush=True)


def target_path(value, resume):
    path = Path(value).expanduser()
    check(path.name and path.name not in {".", ".."}, "Choose a named directory.")
    path = path.parent.resolve(strict=True) / path.name
    check(not path.is_symlink(), "Target must not be a link.")
    if resume:
        check(path.is_dir() and path.stat().st_uid == os.getuid()
              and path.stat().st_mode & 0o077 == 0, "Resume needs your private restore directory.")
    else:
        check(not path.exists(), "Target exists. Choose a new path or resume verified setup.")
        check(os.access(path.parent, os.W_OK | os.X_OK), "Parent not writable. Try ~/asmep.")
    return path


def verify_existing(root, hashes):
    for name, digest in hashes.items():
        path = root / name
        check(path.is_file() and path.resolve() == path, "Missing or redirected file: " + name)
        with path.open("rb") as handle:
            check(transfer(handle) == digest, "Restored file changed: " + name)


DJANGO_CHECK = """
from pathlib import Path
import django
from django.conf import settings
from django.core.management import call_command
from django.db import connection
from django.db.migrations.executor import MigrationExecutor
path = Path("db.sqlite3").resolve(strict=True)
db = settings.DATABASES["default"]
if db["ENGINE"] != "django.db.backends.sqlite3" or Path(db["NAME"]).resolve() != path:
    raise RuntimeError("Expected the local SQLite snapshot")
db["NAME"] = path.as_uri() + "?mode=ro&immutable=1"
db["OPTIONS"] = {"uri": True}
django.setup()
call_command("check")
executor = MigrationExecutor(connection)
executor.loader.check_consistent_history(connection)
plan = executor.migration_plan(executor.loader.graph.leaf_nodes())
print("Pending migrations:", len(plan))
for migration, backwards in plan:
    print("  ", migration)
if plan:
    print("Owner review required before startup. No migrations applied.")
"""


def setup(root):
    tools = ["node", "pnpm", "pdftotext", "libreoffice", "fc-match"]
    missing = [t for t in tools if not shutil.which(t)]
    if missing or sys.version_info < (3, 12):
        print("Use Python 3.12+, Node 22 and pnpm 9.12.0. Missing tools:", ", ".join(missing))
        subprocess.run(["bash", "scripts/setup-linux.sh", "--packages"], cwd=root, check=True)
        raise RuntimeError("Provision Linux prerequisites, then resume.")
    env = os.environ.copy()
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONHOME", None)
    env["PYTHON"] = sys.executable
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["DATABASE_URL"] = "sqlite:///" + str(root / DATABASE)
    env["DJANGO_SETTINGS_MODULE"] = "config.settings.local"
    env["HRMS_OFFER_EMAIL_ENABLED"] = "0"
    subprocess.run(["bash", "scripts/setup-linux.sh"], cwd=root, env=env, check=True)
    subprocess.run([".venv/bin/python", "-B", "-c", DJANGO_CHECK],
                   cwd=root / "backend", env=env, check=True)


def main():
    parser = argparse.ArgumentParser(prog="restore-full.sh", description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--target", help="New directory under an existing parent")
    parser.add_argument("--resume", action="store_true", help="Retry setup after checking restored files")
    parser.add_argument("--extract-only", action="store_true", help="Skip installation and Django checks")
    args = parser.parse_args()
    check(sys.version_info >= (3, 10), "Install Python 3.10+ with SQLite support.")
    check(os.geteuid() != 0, "Use a non-root account.")
    check(shutil.which("gpg"), "Install GnuPG. On Ubuntu use sudo apt install gnupg")
    check(args.archive.is_file(), "Archive not found.")
    sidecar = Path(str(args.archive) + ".sha256")
    check(sidecar.is_file(), "Keep the matching .sha256 file beside the archive.")
    expected = sidecar.read_bytes().split()[0]
    with open("/dev/tty", "r") as tty, args.archive.open("rb") as file:
        sys.stdin = tty
        check(transfer(file).encode() == expected, "Archive checksum mismatch.")
        print("Encrypted file checksum OK.")
        value = args.target or input("Restore directory [~/asmep]: ").strip() or "~/asmep"
        root = target_path(value, args.resume)
        print("Verifying backup contents. Use only your own trusted archive.")
        secret = getpass.getpass("Backup passphrase: ").encode() + b"\n"
        check(1 < len(secret) <= 1025, "Invalid passphrase length.")
        with decrypt(file, secret) as stream:
            verified = inspect_archive(stream)
        layout, hashes, size, manifest = verified
        print("Verified", manifest["files"], "files including", manifest["media_files"], "media files.")
        if ".env" not in hashes:
            print("No root .env in this backup. Restore external settings before startup.")
        if args.resume:
            verify_existing(root, hashes)
        else:
            check(shutil.disk_usage(root.parent).free >= size + 64 * BLOCK, "Insufficient extraction space.")
            root.mkdir(mode=0o700)
            print("Extracting to", root, flush=True)
            with decrypt(file, secret) as stream:
                check(inspect_archive(stream, root, layout) == verified, "Archive changed during restore.")
        del secret
        sqlite_check(root)
        if args.extract_only:
            print("Extraction verified. Setup skipped.")
            return
        try:
            print("Setup installs packages and runs code from this backup.", flush=True)
            setup(root)
        except (Exception, KeyboardInterrupt):
            print("After fixing prerequisites, rerun the same command with --resume --target",
                  shlex.quote(str(root)), file=sys.stderr)
            raise
    print("Restore and checks completed:", root)
    print("Review .env, host paths and migration status before starting services.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as error:
        print("Restore stopped:", error, file=sys.stderr)
        sys.exit(1)
PY
