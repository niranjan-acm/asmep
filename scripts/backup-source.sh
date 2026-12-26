#!/usr/bin/env bash
# Source only. Use make backup to include the SQLite snapshot, media and private documents.
# GNU tar. Write only new archives in an existing private directory outside the checkout.
set -euo pipefail
umask 077
set -C
unset TAR_OPTIONS
root="$(cd "$(dirname "$0")/.." && pwd -P)"
cd "$root"
inputs=(README.md AGENTS.md Makefile docker-compose.yml docker-compose.deploy.yml backend frontend ai-service contracts scripts docs)
for path in .editorconfig .pre-commit-config.yaml CLAUDE.md GEMINI.md .aider.conf.yml; do
  if [[ -f "$path" ]]; then inputs+=("$path"); fi
done
# Keep the application template even though other business documents are private.
template=backend/modules/hrms/templates/hrms/offers/offer_letter.docx
[[ -s "$template" && ! -L "$template" ]] || { echo "Missing offer template" >&2; exit 1; }
# Keep environment examples in the separately reviewed configuration bundle.
archive() {
  tar --create --gzip --file=- --exclude-from=scripts/backup-exclude.txt -- "${inputs[@]}"
}
if [[ ${1:-} = --list ]]; then
  archive | tar -tzf -
  exit 0
fi
dest="$(cd "${1:?Supply an existing private backup directory or --list}" && pwd -P)"
case "$dest/" in "$root/"*) echo "Choose a directory outside the project." >&2; exit 1;; esac
cd "$dest"
name="asmep-source-$(date -u +%Y%m%dT%H%M%SZ)-$$.tar.gz"
(cd "$root" && archive) > "$name"
tar -tzf "$name" "$template" README.md frontend/pnpm-lock.yaml backend/requirements/base.txt docs/memory/README.md >/dev/null
sha256sum "$name" > "$name.sha256"
echo "Source only: $dest/$name"
echo "Also preserve database, media, private documents, secrets and any external object storage."
