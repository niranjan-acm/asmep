#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1:-} = --backup ]]; then
  command -v gpg
  python3 -B -c 'import sqlite3, tarfile, gzip, hashlib, sys; print(sys.version, sqlite3.sqlite_version); sys.exit(sys.version_info < (3, 10))'
  exit 0
fi
if [[ ${1:-} = --docker ]]; then
  docker --version
  docker compose version
  docker info --format '{{.ServerVersion}}'
  exit 0
fi
missing=0
for tool in "${PYTHON:-python3}" node pnpm pdftotext libreoffice fc-match; do
  if ! command -v "$tool" >/dev/null; then echo "Missing $tool" >&2; missing=1; fi
done
if (( missing )); then exit 1; fi
"${PYTHON:-python3}" -c 'import sys,venv; print(sys.version); sys.exit(sys.version_info < (3,12))'
node --version
node -e 'if (Number(process.versions.node.split(".")[0]) < 20) process.exit(1)'
[[ "$(pnpm --version)" = 9.12.0 ]] || { echo "Expected pnpm 9.12.0" >&2; exit 1; }
pdftotext -v
libreoffice --headless --version
fc-match 'Liberation Sans'
[[ -s backend/modules/hrms/templates/hrms/offers/offer_letter.docx ]]
if [[ ${1:-} != --tools ]]; then
  for service in backend ai-service; do
    "$service/.venv/bin/python" -m pip check
  done
  backend/.venv/bin/python -c 'import django, docx, docxtpl, jinja2, openpyxl, psycopg'
  ai-service/.venv/bin/python -c 'import fastapi, httpx, pydantic_settings, uvicorn'
  [[ -x frontend/apps/web/node_modules/.bin/vite ]]
fi
echo "Local prerequisites checked. No database or provider checks performed."
