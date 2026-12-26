#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../frontend"
[[ "$(pnpm --version)" = 9.12.0 ]] || { echo "Install pnpm 9.12.0 first." >&2; exit 1; }
pnpm install --frozen-lockfile
pnpm typecheck
