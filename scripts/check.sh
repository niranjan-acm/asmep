#!/usr/bin/env bash
# Single "definition of done" gate. Used by humans, CI, pre-commit and every AI agent.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

echo "== backend =="
cd "$ROOT/backend"
ruff check .
ruff format --check .
lint-imports
python manage.py makemigrations --check --dry-run
pytest -q

echo "== ai-service =="
cd "$ROOT/ai-service"
pytest -q

if [ -d "$ROOT/frontend/node_modules" ]; then
  echo "== frontend =="
  cd "$ROOT/frontend"
  pnpm -r typecheck
fi
echo "All checks passed."
