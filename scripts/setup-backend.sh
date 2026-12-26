#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
if [[ ! -d .venv ]]; then "${PYTHON:-python3}" -m venv .venv; fi
.venv/bin/python -m pip install -r requirements/dev.txt
.venv/bin/python -m pip check
.venv/bin/python -c 'import django, docx, docxtpl, jinja2, openpyxl, psycopg'
