# ASMEP Company Platform

ASMEP helps engineering companies manage people, projects, purchasing and design work.
Tenants keep their data separate. All modules share sign-in, role-based access and audit records.

[Quick start](#quick-start) · [Project status](docs/PROJECT-STATUS.md) · [Owner checklist](docs/TESTING-CHECKLIST.md) · [Resume work](docs/DEVELOPMENT-RESUME.md)

## Business modules

| Module | Scope |
| --- | --- |
| HRMS | Recruitment, onboarding, attendance, leave, payroll and employee exits |
| Project management (PMG) | Projects, company and branch links, and manager assignments |
| Procurement | Purchasing workflows |
| Engineering | Architecture, electrical, mechanical, plumbing and structural work on one shared engine |

**Current status.** Architecture checks pass. Provider startup, tenant isolation and
project handovers still need runtime verification. See [project memory](docs/memory/README.md)
for the latest handoff and pending HRMS work.

## Quick start

Use a fresh, isolated development environment. Docker Compose runs migrations automatically.
For existing data, follow [backup and restore](docs/BACKUP-RESTORE.md) first.

**Requirements** · Docker with Compose v2, Node.js 22 and pnpm 9.12.0.
For native setup, see [Linux installation](docs/INSTALLATION.md).

1. From the repository root, create `.env` only if it does not exist.

   ```sh
   cp -n .env.example .env
   ```

   In PowerShell, use `if (!(Test-Path .env)) { Copy-Item .env.example .env }`.
   Review the settings and keep the file private. Set `AI_LLM_API_KEY` only for provider-backed AI features.

2. Start the backend and supporting services.

   ```sh
   docker compose up -d --build
   ```

   Check [API health](http://localhost:8000/health/). For a fresh demo database only,
   run `make demo`. Never bootstrap demo data on a restored system.

3. Start the web app in a second terminal.

   ```sh
   cd frontend
   pnpm install
   pnpm dev
   ```

   Open [ASMEP](http://localhost:5173) or [API docs](http://localhost:8000/api/docs/).
   The API uses port 8000, the AI service uses 8100 and the [MinIO console](http://localhost:9001/) uses 9001.

<details>
<summary>Local demo accounts and API sign-in</summary>

The sample bootstrap uses `admin` with the password supplied to `--admin-password`.
The original local example uses `Admin@12345`. Demo users `hr1`, `manager1`, `emp1`
and `emp2` use `Demo@12345`. Both employees report to `manager1`.
Keep demo credentials confined to isolated development.

Send a username and password to `POST /api/v1/auth/token/`.
Use the returned access token in `Authorization: Bearer <token>`.

</details>

<details>
<summary>Native Linux setup</summary>

Run `bash scripts/setup-linux.sh --packages` to review Ubuntu prerequisites.
Install Python 3.12, pip, PostgreSQL 16 with pgvector, Redis 7, Poppler,
LibreOffice Writer, fontconfig and Liberation fonts. Then run
`bash scripts/setup-linux.sh` as the developer. Backend and AI use separate environments.

For manual Django setup, replace Docker hostnames such as `db`, `redis` and
`minio` in the local environment with reachable addresses. On a fresh development database, run

```sh
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py runserver
```

For optional sample data, use `python manage.py bootstrap_hrms --admin-password '<local-password>' --demo`
before starting the server.

</details>

## Architecture and repository map

```text
React web app ──────────┐
                        ├──► Django REST API ──► Business modules ──► Tenant data
FastAPI chatbot (JWT) ──┘                             │
                                            Kernel contracts and events
```

| Path | What lives here |
| --- | --- |
| `frontend/` | React, TypeScript and Vite app, features and shared pnpm packages |
| `backend/modules/` | Django business modules, APIs, services, selectors and models |
| `backend/kernel/` | Tenancy, accounts, permissions, auditing, contracts and events |
| `backend/config/` | Django settings, routes and Celery configuration |
| `ai-service/` | FastAPI chatbot, retrieval, tools and safety checks |
| `contracts/` | OpenAPI and versioned event schemas |
| `scripts/`, `docs/` | Setup, checks, scaffolding, guides and decisions |

The Docker stack includes PostgreSQL 16 with pgvector, Redis 7, MinIO and Celery workers and scheduler.

### Development rules

- Use [kernel contracts](docs/ARCHITECTURE-CONTRACTS.md) for immediate answers and domain events for asynchronous work.
  Never import another module directly or dynamically, including its interfaces. Keep linter exceptions disabled.
- Scope reads and writes to the current tenant. Keep reads in selectors, writes in services and audit every state change.
- Share frontend code through `frontend/packages/`. Keep features independent and regenerate API types instead of editing generated files.
- The AI service calls Django with the user's token. Write tools require confirmation.

See [repository rules](AGENTS.md), [architecture decisions](docs/adr/) and [coding agent setup](docs/ai-agents.md).

## Common commands

| From the repository root | Purpose |
| --- | --- |
| `make up` / `make down` | Start or stop the development stack |
| `make migrate` | Apply migrations in the backend container |
| `make test` | Run backend and AI tests |
| `make check` | Run lint, architecture, migration and test checks |
| `make schema` | Refresh `contracts/openapi/schema.yaml` after API changes |
| `make module name=<name>` | Scaffold a business module |
| `cd frontend && pnpm typecheck` | Check frontend types |

## Operations

<details>
<summary>SQLite backup, recovery and machine transfers</summary>

Pause writers and edits before running `make backup` as the application owner.
Keep the passphrase separately. Copy the verified encrypted archive and checksum
from `~/ASMEP-BACKUPS/` off the machine. The backup covers local SQLite, media,
environment files, business documents and memory. Handle remote stores and external keys separately.

For [standalone recovery](docs/BACKUP-RESTORE.md#standalone-restore), place a trusted
`scripts/restore-full.sh` beside the archive and matching `.sha256` file.
Run `bash restore-full.sh NAME.tar.gz.gpg` as a normal user and choose a new directory.
Setup needs network access and runs code from the archive. Older OPS-002 format 1 backups are supported.

Review source-only packages with `bash scripts/backup-source.sh --list`.
Preserve data, business documents and environment files separately.
See [backup and recovery](docs/BACKUP-RESTORE.md) for the full procedure.

</details>

<details>
<summary>Deployment and restricted onboarding</summary>

For a configured deployment with initialized or restored PostgreSQL, follow
[deployment and owner checks](docs/DEPLOYMENT.md). Use the standalone deployment
file for controlled restores. Behind a TLS proxy, run
`ASMEP_ENV_FILE=/secure/asmep/deploy.env bash scripts/deploy.sh`.

The standalone `/onboarding` portal has email and local preview off by default.
[Invitation setup](docs/HRMS-PHASE-4-RECRUITMENT.md#local-invitation-preview)
starts at migration 0023. The [REC-010 through REC-014 checklist](docs/HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014)
covers migrations through 0028 for that checkpoint. Verify the target environment
before rollout. Seed navigation, review grants and templates, regenerate the API
contract and keep `HRMS_PRIVATE_KEY` stable. PDF processing needs pdftotext and LibreOffice.

</details>
