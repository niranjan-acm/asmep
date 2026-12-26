#!/usr/bin/env bash
# Native development setup, run as the developer after system provisioning.
set -euo pipefail
cd "$(dirname "$0")/.."
if [[ ${1:-} = --packages ]]; then
  echo 'sudo apt-get update'
  echo 'sudo apt-get install python3 python3-venv python3-pip build-essential python3-dev libpq-dev poppler-utils libreoffice-writer fontconfig fonts-liberation ca-certificates make curl'
  exit 0
fi
if (( EUID == 0 )); then echo "Run as a non-root developer." >&2; exit 1; fi
bash scripts/verify-environment.sh --tools
bash scripts/setup-backend.sh
bash scripts/setup-frontend.sh
bash scripts/setup-ai-service.sh
bash scripts/verify-environment.sh
echo "Dependencies ready. Review environment and database instructions in docs/INSTALLATION.md."
