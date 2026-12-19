#!/usr/bin/env bash
# Install only the repository's development hooks, even if Make is unavailable.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ -d backend/.venv/bin ]]; then
  export PATH="$PWD/backend/.venv/bin:$PATH"
fi
python3 -m unittest discover -s scripts -p 'test_agent*.py'
if ! command -v pre-commit >/dev/null || ! command -v lint-imports >/dev/null; then
  echo 'Install backend/requirements/dev.txt in the project virtual environment first.' >&2
  exit 1
fi
pre-commit validate-config
pre-commit install --install-hooks
