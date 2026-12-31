# Move ASMEP without losing data

The owner runs all backup and restore commands. Use trusted, private storage outside
the project. Treat source, business documents and database dumps as confidential.
Keep an encrypted off-machine copy and store its recovery keys separately.

## One-command SQLite backup

Use this workflow for the owner-confirmed native installation with `backend/db.sqlite3`
and local uploads. The manual database and source-only steps below are alternatives.
The full script does not require a PostgreSQL client, sqlite3 CLI, Docker or MinIO client.

1. Use the account that owns the installation. Check Python 3.10+ with sqlite3 and
   GnuPG 2.2+ using `bash scripts/verify-environment.sh --backup`.
2. Pause Django, worker, beat, imports, other writers and project edits. Confirm the active
   database is `backend/db.sqlite3`. The tool uses this fixed path and does not infer the
   live database from environment files. Check that media really lives in `backend/media`.
3. Run `make backup` at the root. Confirm with `YES` only after pausing writes.
   Missing root .env or empty local media requires an additional explicit confirmation.
   Cancel if unexpected. Enter the same strong new passphrase twice. Keep it in a separate
   vault. No recovery key is created.
4. Wait for the verified archive path and counts. Copy both files to encrypted off-site
   storage and verify the copy. Resume writers after success or after resolving a failure.

```bash
make backup
# Alternative when Make is unavailable
bash scripts/backup-full.sh
```

The default output is `~/ASMEP-BACKUPS/ASMEP-FULL-<UTC>.tar.gz.gpg` plus its
`.sha256` companion. To change it, set `ASMEP_BACKUP_DIR` to a private, user-owned
directory outside the repository. The directory must have mode 0700 or stricter.
Use a trusted encrypted filesystem with space for the archive and a temporary plaintext
SQLite snapshot. The script checks estimated free space, creates the snapshot via SQLite's
backup API, checks its integrity and streams a compressed tar to GnuPG. The snapshot
directory is temporary and private. After a machine crash inspect the destination privately
for interrupted snapshot directories or partial output. Never rely on a failed run.

The archive includes both services, frontend, dependencies manifests, lockfiles, deployment
scripts, docs including private sources, project memory, local .env files, local media and
the database snapshot containing signed offer documents. Paths match the project root.
It adds backup-manifest.json, RESTORE-INSTRUCTIONS.md and internal SHA256SUMS.
The tool reads back the encrypted output and checks all file hashes before writing the
external checksum. Source changes detected during collection cause failure. This check
cannot replace pausing writers. Symlinks and special files in the selected set block backup.

The shared exclusion file skips caches, venvs, package downloads, logs, builds, previous
archives and loose key files. The full workflow specifically includes .env files, docs
and local media. It omits Git metadata and history, remote buckets, external mounts outside
the selected paths, system configuration and secrets held outside project environment files.
Preserve any required certificates, private keys, server settings and repository history
separately. Treat every archive as confidential.

### Standalone restore

For the native SQLite format 1 backup, take these three files to a private local folder
on the destination Linux machine. Preserve their original names.

- A trusted copy of `scripts/restore-full.sh` from the source machine.
- The complete `ASMEP-FULL-*.tar.gz.gpg` archive.
- The matching `.tar.gz.gpg.sha256` sidecar from the verified backup run.

The archive may predate this script. There is no need to repackage it. Use backups from
a trusted source only. A checksum beside a file cannot prove who supplied both files.
Use a non-root account, a terminal, Bash, GnuPG 2.2+ and Python 3.10+ including sqlite3.
Use a private Linux filesystem with adequate free space for the files and dependency
downloads. On WSL prefer the Linux home directory over a Windows-mounted path.
For a full setup provision the [native toolchain](INSTALLATION.md) including Python
3.12+ with venv, Node 22, pnpm 9.12.0, Poppler, Writer and fonts first. On a fresh
account with a missing GnuPG keyring, initialize it with `gpg --list-keys >/dev/null`.

```bash
cd ~/Downloads
archive=ASMEP-FULL-20261226-132730-140539Z.tar.gz.gpg
bash restore-full.sh "$archive"
```

The example matches the owner-reported 582 files including 2 media files.
Replace the name for other backups. Enter the original passphrase at the hidden prompt.
The default destination is `~/asmep`. Supply `--target /var/www/html/asmep` to choose a
different new directory under an existing writable parent. An existing directory is
refused even when empty. The optional `make restore ARCHIVE=/absolute/path/to/file.tar.gz.gpg`
shortcut requires a checkout containing the new Makefile.

The script checks the sidecar, decrypts to a verification stream, checks the file list,
internal hashes, manifest and archive paths, then decrypts again to extract into the new
private directory. It omits the three backup-only metadata files. It checks the SQLite
snapshot in read-only mode. It runs the restored setup scripts, including both virtual
environments and frontend typechecks, followed by Django checks and a read-only migration
plan against the restored local database. Pending migrations require owner review.
No database migration, bootstrap, server startup or privileged installation is performed.

For a data-only restore or to inspect trusted files before installing packages, use
the first command below. Use the second command to finish setup, including after a
dependency failure. Keep the archive and sidecar available.

```bash
bash restore-full.sh "$archive" --target "$HOME/asmep-new" --extract-only
bash restore-full.sh "$archive" --target "$HOME/asmep-new" --resume
```

Resume rechecks the original files against the encrypted archive before rerunning
setup. Use only your private unmodified restore directory. Additional files such as
venvs are reused. After a partial extraction, checksum failure or database change,
choose a new destination and start again. The script leaves failed directories intact.
If setup stops, provision missing packages and check the network, then resume.
Setup may download Python and Node packages and execute their installation scripts.

Review restored environment files, external keys, host paths, local URLs and sender settings
privately before starting services. Django checks use a temporary process-level SQLite URL
and local settings. Verify the real startup environment separately. Confirm tenants, logins,
counts, uploads and signed offers against the original installation. Preserve the old
machine until the owner has completed these checks. An older archive contains its original
project memory and scripts. Keep this standalone script with the recovery set.

### Verify and restore a full archive

Keep the archive and sidecar together under their original names. Use a trusted copy of
the verifier scripts from this release. For a bare machine, the external checksum can
also be checked with `sha256sum -c` in the archive directory.

```bash
archive="$HOME/ASMEP-BACKUPS/REPLACE-WITH-ACTUAL-NAME.tar.gz.gpg"
bash scripts/verify-backup.sh "$archive"
```

After verification, use a new empty location and stop on any error. Do not extract into
a running installation. The following owner commands separate backup metadata from the
restored project so the next backup can run normally.

```bash
set -euo pipefail
umask 077
target="$HOME/asmep-recovery-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -m 700 "$target"
gpg --decrypt "$archive" | tar --keep-old-files --no-same-owner --exclude=backup-manifest.json --exclude=SHA256SUMS --exclude=RESTORE-INSTRUCTIONS.md -xzf - -C "$target"
cd "$target"
python3 -B -c 'import sqlite3; db=sqlite3.connect("file:backend/db.sqlite3?mode=ro",uri=True); print(db.execute("PRAGMA integrity_check").fetchall()); db.close()'
```

Expect one result containing `ok`. Review restored .env files and host-specific paths privately.
Keep the original encryption key. Install dependencies using [Linux setup](INSTALLATION.md).
Confirm tenant, employee counts, signed PDFs and uploaded media before switching traffic.
Do not run the demo seed or point deployment Compose at an empty PostgreSQL volume.
Keep the source machine until a restore drill succeeds.

## 1. Identify the live state

Record the running release, tenant identifiers, schema versions, database engine and version,
media path or volume, object buckets, service versions and enabled jobs privately.
Inspect the active DATABASE_URL locally without sharing it. The development Compose database
is PostgreSQL `platform`. The standalone deployment uses PostgreSQL `asmep`.
Django can fall back to `backend/db.sqlite3`. An old SQLite file alone proves nothing
about the active database. Back up every live environment separately.

Plan downtime. Pause web writes, workers, beat, imports and external integrations.
Drain or document pending jobs. Keep the database server available for a logical dump.
Keep writes paused until the database and files represent the same point in time.
Avoid replaying old broker tasks on the target.

## 2. Source and private files

Use a new empty directory owned by you. GNU tar, Bash, gzip and sha256sum are required.

```bash
umask 077
set -o noclobber
export BACKUP_DIR=/secure/backups/asmep-YYYYMMDD-HHMM
mkdir -m 700 "$BACKUP_DIR"
bash scripts/backup-source.sh --list
bash scripts/backup-source.sh "$BACKUP_DIR"
```

Review the listing and the exclusion file before archiving. The script takes the named
application directories, contracts, documentation, memory, migrations, deployment files,
pnpm lockfile and the runtime offer DOCX. It omits virtual environments, dependency
downloads, caches, builds, logs, databases, uploads, environment files and private sources.
Name filters cannot identify every secret. Review custom files, symlinks, local configuration,
ignored files and data stored outside the repository. Preserve source history separately
under owner control. Before using source control on a restored working copy, the owner
should restore the repository ignore rules and CI configuration from the trusted repository.
The source archive excludes root `.gitignore`, `.github`, history and local editor settings.
Only use a successful archive with a matching checksum. Never overwrite the only copy.

Archive private documents separately. Add other private folders and any custom business
files excluded by the patterns. The following captures the source collection and design DOCX.

```bash
tar -czf "$BACKUP_DIR/business.tar.gz" docs/sources docs/ASMEP-HRMS-Database-Design-v1.4.docx
```

Store the root and service environment files, reviewed example files, original Django
SECRET_KEY, any encryption material, database credentials, provider configuration,
TLS and reverse-proxy settings in an encrypted vault. Preserve the original key needed
to read existing protected records. Keep credentials out of public archives and logs.

## 3. Database and media

Choose the commands matching your installation. Use a compatible PostgreSQL client,
private connection settings and a new destination. Preserve any custom roles, grants,
extensions and tablespaces separately. The examples restore into a single application owner.

**Native PostgreSQL** with the correct PGHOST, PGPORT, PGUSER and PGDATABASE set
and credentials obtained privately:

```bash
pg_dump -Fc --file="$BACKUP_DIR/database.dump"
pg_restore --list "$BACKUP_DIR/database.dump" >/dev/null
```

**Standalone deployment** with the Bash `stack` array from [deployment](DEPLOYMENT.md):

```bash
"${stack[@]}" exec -T db pg_dump -U asmep -d asmep -Fc > "$BACKUP_DIR/database.dump"
"${stack[@]}" exec -T db pg_restore --list < "$BACKUP_DIR/database.dump" >/dev/null
"${stack[@]}" run --rm --no-deps -T backend tar -C /app/media -czf - . > "$BACKUP_DIR/media.tar.gz"
```

For development Compose, substitute `docker compose exec -T db pg_dump -U platform -d platform -Fc`
with a redirected dump file, and archive the host media directory below.

**SQLite** only when this is the live database. Adjust the source path if needed.
Use a new destination and confirm integrity returns `ok`.

```bash
test -s backend/db.sqlite3 && sqlite3 -readonly backend/db.sqlite3 ".backup '$BACKUP_DIR/database.sqlite3'"
sqlite3 -readonly "$BACKUP_DIR/database.sqlite3" 'PRAGMA integrity_check'
```

**Native or development media** including uploaded employee files and resumes:

```bash
tar -C backend/media -czf "$BACKUP_DIR/media.tar.gz" .
```

Check the configured storage first. Record genuinely unused paths as empty. Generated
offer DOCX, PDF and signed PDF are currently database records. The source DOCX template
cannot replace them. For active MinIO or other object storage, export all required objects,
versions, metadata and policies using the provider's backup tools. Verify object counts
and a sample download. Docker named volumes live separately from the checkout.

## 4. Verify before moving

In the private backup directory, record checksums for all applicable files. Example for
PostgreSQL with local media:

```bash
cd "$BACKUP_DIR"
sha256sum asmep-source-*.tar.gz database.dump media.tar.gz business.tar.gz > SHA256SUMS
sha256sum -c SHA256SUMS
```

Use database.sqlite3 for SQLite. Include any additional exports. Verify checksums again
at the destination using a trusted copy of the manifest. Inspect archive members for unsafe
paths and links. Test restoration on an isolated machine before retiring the source.

## 5. Restore into empty targets

1. Extract the trusted source archive into a fresh empty project directory. Restore
   business.tar.gz only for authorized development users. Restore private settings from
   the vault and update machine-specific addresses. Do not copy venv or node_modules.
2. Follow [installation](INSTALLATION.md) or the initial deployment steps. Keep jobs,
   outbound email and traffic disabled. Confirm the target database and media are empty.
3. For native PostgreSQL, create an empty database with required extensions available.
   Set the target connection privately and use
   `pg_restore --exit-on-error --single-transaction --no-owner --no-privileges -d "$PGDATABASE" "$BACKUP_DIR/database.dump"`.
   Reapply reviewed custom grants separately. For the standalone deployment use the commands below.
4. For SQLite restore the verified file to the configured empty location with the application
   stopped. Example from the project root:
   `test ! -e backend/db.sqlite3 && install -m 600 "$BACKUP_DIR/database.sqlite3" backend/db.sqlite3`.
   Verify ownership. SQLite to PostgreSQL requires a separate migration project.
5. For host media, create an empty folder and use
   `tar --keep-old-files --no-same-owner -C backend/media -xzf "$BACKUP_DIR/media.tar.gz"`
   as the service owner. Restore any external object stores and verify paths.

Standalone PostgreSQL and media restore from the root, with the target database running:

```bash
"${stack[@]}" exec -T db pg_restore -U asmep -d asmep --exit-on-error --single-transaction --no-owner --no-privileges < "$BACKUP_DIR/database.dump"
"${stack[@]}" run --rm --no-deps -T backend tar --keep-old-files --no-same-owner -C /app/media -xzf - < "$BACKUP_DIR/media.tar.gz"
```

Stop on any error. Compare migration state, employee and tenant totals, permissions,
a protected field, an uploaded resume and a signed offer against the source. Review
pending migrations before applying them. Follow the deployment acceptance checks before
opening traffic. Preserve the original machine and backup until restore has been verified.
