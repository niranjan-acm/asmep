# ASMEP Company Platform

## Restricted onboarding

Use [REC-008 setup and verification](docs/HRMS-PHASE-4-RECRUITMENT.md#local-invitation-preview)
for invitation delivery and the standalone `/onboarding` portal. Email and local
preview are off by default. Invitation support starts at migration 0023.

For the full onboarding workflow, follow the [REC-010 through REC-014 checks](docs/HRMS-PHASE-4-RECRUITMENT.md#owner-checks-for-rec-010-through-rec-014).
Apply migrations through 0028 after testing, seed navigation, review grants and
regenerate the API contract. Keep HRMS_PRIVATE_KEY stable. PDF processing uses
pdftotext and LibreOffice. Review statutory and appointment templates before rollout.

## One-command backup for the current SQLite installation

Pause all writers and edits, then run `make backup` from the root as the application owner.
It prompts for confirmation and a new backup passphrase. Preserve the passphrase separately.
Copy the verified encrypted archive and checksum from `~/ASMEP-BACKUPS/` off the machine.
See [full backup and recovery](docs/BACKUP-RESTORE.md#one-command-sqlite-backup).
The scoped backup includes backend/db.sqlite3, local backend/media, project .env files,
business documents and development memory. Remote stores and external keys require separate handling.

## Standalone SQLite restore

Copy a trusted `scripts/restore-full.sh` beside the encrypted archive and matching
`.sha256` file. This also works with OPS-002 format 1 backups made before this script
existed. From that directory run `bash restore-full.sh NAME.tar.gz.gpg` as a normal user.
Choose a new directory. Setup runs code from the archive and needs network access.
See [restore and resume](docs/BACKUP-RESTORE.md#standalone-restore) for prerequisites,
verification and recovery after interrupted setup.

## Moving to another Linux machine

| Goal | Start here |
| --- | --- |
| Preserve source, uploads, data and keys | [Backup and restore](docs/BACKUP-RESTORE.md) |
| Resume the current HRMS work | [Development handoff](docs/DEVELOPMENT-RESUME.md) and [memory](docs/memory/README.md) |
| Set up native development | [Linux installation](docs/INSTALLATION.md) |
| Build and start the isolated deployment stack | [Deployment and owner checks](docs/DEPLOYMENT.md) |

Run `bash scripts/setup-linux.sh --packages` to show Ubuntu prerequisites. Native setup
uses separate backend and AI virtual environments and the frontend lockfile.
The backend needs Poppler for resumes and LibreOffice Writer with fonts for offer PDFs.
After provisioning, run `bash scripts/setup-linux.sh` as the developer.

For a separate **source-only** package, use `bash scripts/backup-source.sh --list` to review paths.
The source archive excludes application data, business documents and environment files.
Keep these separately before moving machines. Never bootstrap demo data on a restore.

For a configured deployment with an initialized or restored PostgreSQL database, run
`ASMEP_ENV_FILE=/secure/asmep/deploy.env bash scripts/deploy.sh` behind a TLS proxy.
The development Compose stack below automatically runs migrations. Use the standalone
deployment file for a controlled restore.

ASMEP is a multi-tenant engineering company platform built as a Django modular monolith, with a React and TypeScript frontend and a separate FastAPI service for AI features.
The platform brings
    - HRMS,
    - Project management (PMG),
    - Procurement,
    - and engineering discipline (Architecture, Electrical, Mechnical, Plumbing, and Structural)
    workflows together behind shared tenant and identity foundations.

## Repository layout

```text
asmep/
|-- .claude/                 # Claude Code project configuration
|-- .cursor/                 # Cursor project configuration
|-- .github/                 # GitHub project configuration
|-- .windsurf/               # Windsurf project configuration
|-- ai-service/              # FastAPI chatbot and AI integrations
|   |-- app/
|   |   |-- agents/           # Assistant orchestration
|   |   |-- api/              # HTTP API routes
|   |   |-- clients/          # Django API client
|   |   |-- guardrails/       # Confirmation and safety checks
|   |   |-- prompts/          # System prompts
|   |   |-- rag/              # Retrieval augmented generation
|   |   |   |-- ingestion/    # Knowledge ingestion
|   |   |   `-- retrieval/    # Knowledge retrieval
|   |   `-- tools/            # Assistant tools
|   |-- evals/                # AI evaluation cases
|   |-- tests/                # AI service tests
|   |-- Dockerfile
|   `-- pyproject.toml
|-- backend/                  # Django REST API
|   |-- config/               # Django settings, URLs, ASGI/WSGI, Celery
|   |   `-- settings/         # Base, local, and production settings
|   |-- kernel/               # Shared platform infrastructure
|   |   |-- accounts/         # Identity and account models
|   |   |-- audit/            # Audit records and services
|   |   |-- common/           # Shared models, APIs, and utilities
|   |   |-- events/           # Domain event publishing and dispatch
|   |   |-- rbac/             # Role based access control
|   |   `-- tenancy/          # Tenant models, context, and managers
|   |-- modules/              # Business capabilities
|   |   |-- disciplines/      # Shared engineering discipline engine
|   |   |   |-- api/v1/       # Discipline endpoints
|   |   |   |-- architecture/ # Architecture discipline config
|   |   |   |-- electrical/   # Electrical discipline config
|   |   |   |-- mechanical/   # Mechanical discipline config
|   |   |   |-- plumbing/     # Plumbing discipline config
|   |   |   `-- structural/   # Structural discipline config
|   |   |-- hrms/             # Human resources
|   |   |   |-- api/v1/
|   |   |   |-- events/
|   |   |   |-- migrations/
|   |   |   |-- models/
|   |   |   |-- selectors/
|   |   |   `-- services/
|   |   |-- pmg/              # Project management
|   |   |   |-- api/v1/
|   |   |   |-- events/
|   |   |   |-- migrations/
|   |   |   |-- models/
|   |   |   |-- selectors/
|   |   |   `-- services/
|   |   `-- procurement/      # Procurement
|   |       |-- api/v1/
|   |       |-- events/
|   |       |-- migrations/
|   |       |-- models/
|   |       |-- selectors/
|   |       `-- services/
|   |-- requirements/         # Base and development dependencies
|   |-- tests/                # Backend-wide tests and fixtures
|   |-- manage.py
|   `-- pyproject.toml
|-- contracts/                # Shared API and event contracts
|   |-- events/               # Versioned domain event schemas
|   `-- openapi/              # Generated OpenAPI schema
|-- docs/                     # Project documentation
|   `-- adr/                  # Architecture decision records
|-- frontend/                 # React + TypeScript pnpm workspace
|   |-- apps/web/             # Vite web application
|   |-- features/             # Product feature areas
|   |   |-- chatbot/
|   |   |-- disciplines/
|   |   |-- hrms/
|   |   |-- pmg/
|   |   `-- procurement/
|   |-- packages/             # Shared frontend packages
|   |   |-- api-client/       # API client and generated types
|   |   |-- auth/             # Authentication package
|   |   `-- ui/               # Shared UI components
|   |-- package.json
|   |-- pnpm-lock.yaml
|   `-- pnpm-workspace.yaml
|-- scripts/                  # Repository checks and module scaffold tool
|-- .env.example              # Local environment template
|-- AGENTS.md                 # Instructions for coding agents
|-- docker-compose.yml        # Local service stack
|-- Makefile                  # Common development commands
`-- README.md
```

## Prerequisites

### Backend

To run the backend in the full Docker-based development stack, install:

- Docker Engine (Linux) or Docker Desktop (Windows/macOS) with Docker Compose v2 support
- Enough free disk space for the service images and database volumes
- Git, if you are cloning the repository

The Compose stack provides PostgreSQL 16 with pgvector, Redis 7, MinIO, the Django API, Celery worker and beat, and the FastAPI AI service. Docker handles the Python 3.12 runtime and Python dependencies for these services.

For backend development directly on your machine instead of in Docker, install:

- Python 3.12 and `pip` for parity with the image. The audited Linux host used Python 3.14.4.
- `poppler-utils`, `libreoffice-writer`, `fontconfig` and `fonts-liberation`
- PostgreSQL 16 with the `vector` extension available (the Compose database image includes pgvector)
- Redis 7, used by Celery
- The development requirements from `backend/requirements/dev.txt`

The root `.env.example` uses Docker service names such as `db`, `redis`, and `minio`. If running Django on your host, copy it to `.env` and change those URLs to host-accessible addresses (typically `localhost` with the Compose-published ports). The backend's local settings load this environment configuration.
```sh
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -r requirements/dev.txt
python manage.py migrate
python manage.py bootstrap_hrms --admin-password 'Admin@12345' --demo
python manage.py runserver
```
API docs: http://localhost:8000/api/docs/
Docker with Postgres and Celery: cp .env.example .env && make up && make demo
Logins created by --demo:
admin / Admin@12345
hr1, manager1, emp1, emp2, all with Demo@12345
emp1 and emp2 report to manager1.
Log in: POST /api/v1/auth/token/ with a username and password returns a JWT. Send it as Authorization: Bearer <token>.


### Frontend

- Node.js 22 for parity with the frontend image. The audited host used Node.js 26.14.0.
- pnpm 9.12.0, as declared by `frontend/package.json` (`corepack enable` can enable the package manager shim)
- Network access to install workspace packages on the first `pnpm install`
- A running backend API at `http://localhost:8000` when using API-backed functionality

The frontend is a Vite development app and does not need a separate web server for local development. The API client package is part of the pnpm workspace.

### Optional AI provider configuration

An AI provider API key is only needed for provider-backed AI features. Set `AI_LLM_API_KEY` in `.env`; the example config selects the Anthropic provider. Keep `.env` private and out of version control.

## Start the development stack

Use only on an isolated development machine. Review the environment file before starting.
When restoring from the source archive, recreate the environment using the installation guide.

From the repository root:

```sh
cp .env.example .env
docker compose up -d --build
```

On Windows PowerShell, copy the environment template with:

```powershell
Copy-Item .env.example .env
```

Start the frontend in a separate terminal:

```sh
cd frontend
pnpm install
pnpm dev
```

The frontend runs at `http://localhost:5173`. The Django API is at `http://localhost:8000`; API documentation is at `http://localhost:8000/api/docs/`, and the health endpoint is `http://localhost:8000/health/`. The AI service listens on port `8100`. MinIO's console is available at `http://localhost:9001/`.

The example environment file is configured for local Docker development. Set `AI_LLM_API_KEY` in `.env` to enable provider-backed AI functionality. Keep `.env` private and out of version control.

## Useful commands

Run these from the repository root unless noted:

| Command | Purpose |
| --- | --- |
| `make up` | Build and start the Docker Compose stack |
| `make down` | Stop the Docker Compose stack |
| `make migrate` | Apply Django migrations in the backend container |
| `make test` | Run backend and AI service pytest suites |
| `make check` | Run the repository's lint, boundary, migration, and test checks |
| `make schema` | Regenerate `contracts/openapi/schema.yaml` after API changes |
| `make module name=<name>` | Scaffold a backend module |
| `cd frontend && pnpm typecheck` | Type-check frontend workspaces |

For setup and build guidance, see [Linux installation](docs/INSTALLATION.md).

## Architecture and contribution notes

- Shared backend infrastructure belongs in `backend/kernel/`; business capabilities belong in modules.
- Modules do not import one another. Use module interfaces or domain events for cross-module communication.
- Keep API views thin; put business rules and writes in services, and reads in selectors.
- Scope business data and API access to the active tenant, and audit state changes.
- The engineering disciplines are configuration on a shared engine and must not depend on each other.
- Frontend feature areas depend on shared `frontend/packages/*`, not on other features.
- Treat `frontend/packages/api-client/src/generated/` as generated output. Regenerate the OpenAPI contract with `make schema` after API changes.

Read [`AGENTS.md`](AGENTS.md) for the full repository conventions and required checks. Architecture decisions are documented in [`docs/adr/`](docs/adr/).

## Shared coding agent setup

See [client setup, shared rules and hooks](docs/ai-agents.md) and [project memory](docs/memory/README.md).
