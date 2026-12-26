#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../ai-service"
if [[ ! -d .venv ]]; then "${PYTHON:-python3}" -m venv .venv; fi
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -c 'import fastapi, httpx, pydantic_settings, uvicorn'
