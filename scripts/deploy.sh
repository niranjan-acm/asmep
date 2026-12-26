#!/usr/bin/env bash
# Owner-run deployment. Database restore and migration are independent operations.
set -euo pipefail
cd "$(dirname "$0")/.."
: "${ASMEP_ENV_FILE:?Set ASMEP_ENV_FILE to the absolute path of the private deployment file}"
[[ "$ASMEP_ENV_FILE" = /* && -f "$ASMEP_ENV_FILE" && -r "$ASMEP_ENV_FILE" ]] || {
  echo "Expected a readable absolute deployment file." >&2
  exit 1
}
compose=(docker compose -p asmep-deploy --env-file "$ASMEP_ENV_FILE" -f docker-compose.deploy.yml)
"${compose[@]}" config --quiet
"${compose[@]}" build
"${compose[@]}" up -d --wait db redis
"${compose[@]}" run --rm --no-deps backend python manage.py check --deploy
if ! "${compose[@]}" run --rm --no-deps backend python manage.py migrate --check; then
  echo "Check database connectivity, restore status and migration plan. No migration was applied." >&2
  exit 1
fi
"${compose[@]}" up -d --no-build --wait --wait-timeout 180
"${compose[@]}" ps
echo "Verify HTTPS, login, protected documents and worker jobs before opening traffic."
