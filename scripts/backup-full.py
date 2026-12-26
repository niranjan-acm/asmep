"""Owner-run encrypted backup for the ASMEP native SQLite installation."""

import argparse
import fnmatch
import getpass
import hashlib
import io
import json
import os
import shutil
import sqlite3
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
from contextlib import closing, contextmanager
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
DATABASE = "backend/db.sqlite3"
MEDIA = "backend/media"
REQUIRED = {
    DATABASE,
    "README.md",
    "AGENTS.md",
    "Makefile",
    "docs/memory/README.md",
    "docs/memory/WORKLOG.md",
    "frontend/pnpm-lock.yaml",
    "backend/requirements/base.txt",
    "backend/modules/hrms/templates/hrms/offers/offer_letter.docx",
    "ai-service/requirements.txt",
    "scripts/backup-full.py",
    "scripts/verify-backup.sh",
}
RESTORE = """Extract the verified archive into a new empty private directory.
The application, database, local media, documents and environment files retain their paths.
Read docs/BACKUP-RESTORE.md and docs/DEVELOPMENT-RESUME.md before starting writers.
Review private configuration and restore external keys separately. Do not seed demo data.
"""
META = {"backup-manifest.json", "SHA256SUMS", "RESTORE-INSTRUCTIONS.md"}


def require(valid, message):
    if not valid:
        raise RuntimeError(message)


def excluded(name, rules):
    path = PurePosixPath(name)
    if path.name in {
        ".git",
        ".gitignore",
        ".github",
        ".gitmodules",
        ".gitattributes",
        ".venv",
        "venv",
        "node_modules",
        "ASMEP-BACKUPS",
        "__pycache__",
    }:
        return True
    if name == MEDIA or name.startswith(("docs/", "backend/media/")):
        return False
    if (
        path.name == ".env"
        or path.name.startswith(".env.")
        or path.name.endswith(".env")
    ):
        return False
    return any(
        fnmatch.fnmatchcase(name if "/" in rule else path.name, rule) for rule in rules
    )


def inventory():
    rules = (ROOT / "scripts/backup-exclude.txt").read_text().splitlines()
    entries = {}

    def visit(folder):
        for p in sorted(folder.iterdir()):
            name = p.relative_to(ROOT).as_posix()
            if (
                name == DATABASE
                or name.startswith(DATABASE + "-")
                or excluded(name, rules)
            ):
                continue
            require(
                name not in META and not any(c in name for c in "\r\n\\"),
                "Unexpected reserved name or unsupported filename.",
            )
            info = p.lstat()
            directory = stat.S_ISDIR(info.st_mode)
            require(
                directory or stat.S_ISREG(info.st_mode),
                f"Review symlink or special file: {name}",
            )
            entries[name] = (
                directory,
                info.st_size,
                info.st_mtime_ns,
                info.st_ctime_ns,
                info.st_ino,
            )
            if directory:
                visit(p)

    visit(ROOT)
    require(
        REQUIRED - {DATABASE} <= entries.keys(), "Required source or template missing."
    )
    require(
        any(k.startswith("docs/sources/") and not v[0] for k, v in entries.items()),
        "Private business sources missing. Check docs/sources.",
    )
    return entries


def confirm(message):
    require(input(message + " Type YES to continue: ").strip() == "YES", "Cancelled.")


def password(new=False):
    require(sys.stdin.isatty(), "Run interactively from a terminal.")
    value = getpass.getpass("Backup passphrase: ")
    require(
        value and len(value.encode()) <= 1024 and not any(c in value for c in "\r\n\0"),
        "Invalid passphrase.",
    )
    if new:
        require(
            len(value) >= 12, "Use a long unique passphrase of at least 12 characters."
        )
        require(value == getpass.getpass("Repeat passphrase: "), "Passphrases differ.")
    return value.encode() + b"\n"


@contextmanager
def gpg(file, secret, encrypt):
    # Passphrase goes through a private descriptor, never command arguments or environment.
    read_fd, write_fd = os.pipe()
    try:
        with os.fdopen(write_fd, "wb") as writer:
            writer.write(secret)
        command = [
            "gpg",
            "--no-options",
            "--batch",
            "--no-tty",
            "--pinentry-mode",
            "loopback",
            "--passphrase-fd",
            str(read_fd),
            "--no-symkey-cache",
            "--output",
            "-",
        ]
        if encrypt:
            command.extend(
                ["--compress-algo", "none", "--cipher-algo", "AES256", "--symmetric"]
            )
        else:
            command.append("--decrypt")
        process = subprocess.Popen(
            command,
            pass_fds=(read_fd,),
            stdin=subprocess.PIPE if encrypt else file,
            stdout=file if encrypt else subprocess.PIPE,
        )
    finally:
        os.close(read_fd)
    with process:
        with process.stdin if encrypt else process.stdout as stream:
            yield stream
        require(process.wait() == 0, "GPG operation failed.")


def digest(stream):
    result = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        result.update(chunk)
    return result.hexdigest()


def sums(files):
    return "".join(f"{files[key]}  {key}\n" for key in sorted(files)).encode()


def add_bytes(archive, name, body):
    entry = tarfile.TarInfo(name)
    entry.mode = 0o600
    entry.size = len(body)
    archive.addfile(entry, io.BytesIO(body))


class HashReader:
    def __init__(self, stream):
        self.stream = stream
        self.hash = hashlib.sha256()

    def read(self, size):
        data = self.stream.read(size)
        self.hash.update(data)
        return data


def pack(stream, entries, snapshot, stamp):
    hashes = {}
    with tarfile.open(fileobj=stream, mode="w|gz", dereference=False) as archive:
        for name in sorted([*entries, DATABASE]):
            path = snapshot if name == DATABASE else ROOT / name
            entry = archive.gettarinfo(str(path), arcname=name)
            if entry.isdir():
                entry.mode = 0o700
                archive.addfile(entry)
                continue
            require(entry.isfile(), f"Unexpected link or special file: {name}")
            entry.mode = 0o700 if entry.mode & 0o111 else 0o600
            with path.open("rb") as source:
                reader = HashReader(source)
                archive.addfile(entry, reader)
                hashes[name] = reader.hash.hexdigest()
        manifest = dict(
            format=1,
            created_utc=stamp,
            database=DATABASE,
            engine="sqlite",
            files=len(hashes),
            media_files=sum(k.startswith(MEDIA + "/") for k in hashes),
            media_directory=MEDIA in entries,
            sqlite_version=sqlite3.sqlite_version,
            python=sys.version.split()[0],
            external_storage_included=False,
        )
        for key, body in [
            ("backup-manifest.json", json.dumps(manifest, indent=2).encode()),
            ("RESTORE-INSTRUCTIONS.md", RESTORE.encode()),
        ]:
            add_bytes(archive, key, body)
            hashes[key] = hashlib.sha256(body).hexdigest()
        add_bytes(archive, "SHA256SUMS", sums(hashes))
    return manifest


def inspect_stream(stream):
    files, seen, metadata = {}, set(), {}
    with tarfile.open(fileobj=stream, mode="r|gz") as archive:
        for entry in archive:
            name = entry.name
            path = PurePosixPath(name)
            require(
                name not in seen
                and path.parts
                and not path.is_absolute()
                and ".." not in path.parts
                and name == path.as_posix()
                and not any(c in name for c in "\r\n\\"),
                "Unsafe or repeated archive path.",
            )
            seen.add(name)
            if entry.isdir():
                continue
            require(entry.isfile(), "Unexpected archive member.")
            with archive.extractfile(entry) as src:
                if name in META:
                    require(entry.size <= 128 * 1024 * 1024, "Invalid metadata size.")
                    metadata[name] = src.read()
                    if name != "SHA256SUMS":
                        files[name] = hashlib.sha256(metadata[name]).hexdigest()
                else:
                    files[name] = digest(src)
    while stream.read(1024 * 1024):
        pass
    require(
        REQUIRED <= files.keys() and META <= metadata.keys(),
        "Missing backup components.",
    )
    require(sums(files) == metadata["SHA256SUMS"], "Internal checksum mismatch.")
    manifest = json.loads(metadata["backup-manifest.json"])
    require(
        manifest["format"] == 1
        and manifest["database"] == DATABASE
        and manifest["files"] == len(files) - 2
        and manifest["media_files"] == sum(k.startswith(MEDIA + "/") for k in files),
        "Manifest mismatch.",
    )
    return manifest


def verify(path, secret=None):
    sidecar = Path(str(path) + ".sha256")
    with path.open("rb") as file:
        checksum = digest(file)
        if secret is None:
            require(
                sidecar.read_text().split()[0] == checksum, "Archive checksum mismatch."
            )
            secret = password()
        file.seek(0)
        with gpg(file, secret, False) as source:
            manifest = inspect_stream(source)
    return checksum, manifest


def snapshot_database(db, destination):
    deadline = time.monotonic() + 600

    def progress(status, remaining, total):
        require(
            time.monotonic() < deadline,
            "SQLite snapshot timed out. Check active writers.",
        )

    with closing(sqlite3.connect(destination)) as target:
        db.backup(target, pages=512, progress=progress)
        require(
            target.execute("PRAGMA integrity_check").fetchall() == [("ok",)],
            "SQLite integrity check failed.",
        )


def create():
    database = ROOT / DATABASE
    require(
        not database.parent.is_symlink()
        and not database.is_symlink()
        and database.is_file()
        and database.stat().st_size > 0,
        "Expected backend/db.sqlite3.",
    )
    folder = (
        Path(os.getenv("ASMEP_BACKUP_DIR") or Path.home() / "ASMEP-BACKUPS")
        .expanduser()
        .resolve()
    )
    require(
        not folder.is_relative_to(ROOT), "Destination must be outside the checkout."
    )
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(
        folder.is_dir()
        and folder.stat().st_uid == os.getuid()
        and not folder.stat().st_mode & 0o077,
        "Use a private output directory owned by your user (mode 0700).",
    )
    print(
        "SQLite only: backend/db.sqlite3. Includes local backend/media, docs and project .env files."
    )
    print("External storage, external keys and source control history are excluded.")
    confirm(
        "Confirm the database path, local storage and that all writers and edits are paused."
    )
    entries = inventory()
    if MEDIA not in entries or not any(
        k.startswith(MEDIA + "/") and not v[0] for k, v in entries.items()
    ):
        confirm(
            "No local media found. Continue only if there are no uploads to preserve."
        )
    if ".env" not in entries:
        confirm(
            "Root .env missing. Confirm required environment and keys are preserved elsewhere."
        )
    required = (
        sum(v[1] for v in entries.values())
        + 4096 * len(entries)
        + 2 * sum(p.stat().st_size for p in database.parent.glob("db.sqlite3*"))
        + 64 * 1024 * 1024
    )
    require(
        shutil.disk_usage(folder).free >= required,
        "Insufficient free space for backup and snapshot.",
    )
    secret = password(new=True)
    now = datetime.now(timezone.utc)
    output = folder / now.strftime("ASMEP-FULL-%Y%m%d-%H%M%S-%fZ.tar.gz.gpg")
    sidecar = Path(str(output) + ".sha256")
    require(not output.exists() and not sidecar.exists(), "Destination already exists.")
    print("Creating private SQLite snapshot and checking integrity...", flush=True)
    with tempfile.TemporaryDirectory(prefix=".asmep-snapshot-", dir=folder) as staging:
        snapshot = Path(staging) / "snapshot.sqlite3"
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:

            def version():
                return db.execute("PRAGMA data_version").fetchone()[0]

            start = version()
            snapshot_database(db, snapshot)
            print("Compressing and encrypting...", flush=True)
            with output.open("xb") as dest:
                with gpg(dest, secret, True) as stream:
                    expected = pack(stream, entries, snapshot, now.isoformat())
                dest.flush()
                os.fsync(dest.fileno())
            require(
                start == version() and entries == inventory(),
                "Source changed during backup. Pause writes and start again.",
            )
    print("Checking encrypted archive and all file hashes...", flush=True)
    checksum, manifest = verify(output, secret)
    require(expected == manifest, "Unexpected backup contents.")
    with sidecar.open("x") as file:
        file.write(f"{checksum}  {output.name}\n")
        file.flush()
        os.fsync(file.fileno())
    print("Verified backup:", output)
    print("Checksum:", sidecar)
    return manifest


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("create")
    commands.add_parser("verify").add_argument("archive", type=Path)
    args = parser.parse_args()
    require(shutil.which("gpg"), "Install GnuPG before running the backup.")
    if args.action == "create":
        manifest = create()
    else:
        _, manifest = verify(args.archive)
        print("Archive verified.")
    print(f"Files: {manifest['files']}, media files: {manifest['media_files']}")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt) as error:
        print(
            f"Backup operation failed: {error}. Do not use incomplete output.",
            file=sys.stderr,
        )
        sys.exit(1)
