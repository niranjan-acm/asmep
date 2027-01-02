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

The Docker stack includes PostgreSQL 16 with pgvector, Redis 7, MinIO and Celery workers and scheduler.
See [backend contracts](docs/ARCHITECTURE-CONTRACTS.md) for details on module communication.

### Project tree

```text
asmep/                              # Contains the ASMEP platform.
├── backend/                        # Runs the Django REST API.
│   ├── config/                     # Configures Django, URL routes and Celery.
│   ├── kernel/                     # Provides shared services for all business modules.
│   │   ├── accounts/               # Manages user accounts and authentication.
│   │   ├── audit/                  # Records who changed what and when.
│   │   ├── common/                 # Provides shared models, API helpers and utilities.
│   │   ├── contracts/              # Defines how modules request data from each other.
│   │   │   ├── projects.py         # Defines project lookups and validation.
│   │   │   ├── workforce.py        # Defines company, branch and manager checks.
│   │   │   └── registry.py         # Connects each contract to its provider.
│   │   ├── events/                 # Publishes and dispatches domain events.
│   │   ├── rbac/                   # Checks roles, permissions and access scopes.
│   │   └── tenancy/                # Keeps each tenant's data separate.
│   ├── modules/                    # Organizes business logic by module.
│   │   ├── hrms/                   # Manages employees, attendance, leave and payroll.
│   │   │   ├── api/                # Exposes HRMS endpoints.
│   │   │   ├── events/             # Handles HRMS domain events.
│   │   │   ├── management/         # Provides HRMS administration commands.
│   │   │   ├── migrations/         # Tracks changes to the HRMS database schema.
│   │   │   ├── models/             # Defines HRMS records and relationships.
│   │   │   ├── selectors/          # Reads HRMS data for views and reports.
│   │   │   ├── services/           # Applies business rules and saves changes.
│   │   │   ├── templates/          # Stores templates for HRMS output.
│   │   │   └── tests/              # Checks HRMS behavior.
│   │   ├── pmg/                    # Manages projects and project assignments.
│   │   ├── procurement/            # Handles purchasing workflows.
│   │   └── disciplines/            # Runs the shared engineering engine.
│   │       ├── architecture/       # Configures architectural work.
│   │       ├── electrical/         # Configures electrical engineering.
│   │       ├── mechanical/         # Configures mechanical engineering.
│   │       ├── plumbing/           # Configures plumbing design.
│   │       └── structural/         # Configures structural engineering.
│   ├── check_architecture.py       # Checks module boundaries and import rules.
│   └── manage.py                   # Runs Django management commands.
├── frontend/                       # Contains the React and TypeScript workspace.
│   ├── apps/web/                   # Runs the web application with Vite.
│   ├── features/                   # Groups screens by business area.
│   │   ├── chatbot/                # Displays the AI assistant.
│   │   ├── disciplines/            # Displays engineering workflows.
│   │   ├── hrms/                   # Provides employee and HR screens.
│   │   ├── pmg/                    # Provides project management screens.
│   │   └── procurement/            # Provides purchasing screens.
│   └── packages/                   # Shares code across frontend features.
│       ├── api-client/             # Connects the web app to the API.
│       ├── auth/                   # Handles sign-in and user sessions.
│       └── ui/                     # Provides reusable interface components.
├── ai-service/                     # Runs the FastAPI assistant.
│   ├── app/                        # Contains the assistant application.
│   │   ├── agents/                 # Coordinates assistant tasks.
│   │   ├── api/                    # Exposes assistant endpoints.
│   │   ├── clients/                # Calls Django APIs on behalf of users.
│   │   ├── guardrails/             # Checks safety and confirmation requirements.
│   │   ├── prompts/                # Stores instructions for the assistant.
│   │   ├── rag/                    # Retrieves relevant reference material.
│   │   └── tools/                  # Defines actions the assistant can take.
│   ├── evals/                      # Stores evaluation cases for the assistant.
│   └── tests/                      # Checks AI service behavior.
├── contracts/                      # Stores shared API and event schemas.
│   ├── events/                     # Defines versioned event formats.
│   └── openapi/                    # Describes API endpoints and data types.
├── docs/                           # Collects project guides and reference material.
│   ├── adr/                        # Records architecture decisions.
│   ├── memory/                     # Tracks completed work and pending checks.
│   ├── sources/                    # Groups source material by purpose.
│   │   ├── business-documents/     # Stores business requirements and references.
│   │   └── workflow/               # Stores workflow references.
│   └── ui-reference/               # Stores interface design references.
├── scripts/                        # Provides setup and development tools.
├── .env.example                    # Lists sample environment settings.
├── docker-compose.yml              # Defines the local development stack.
├── Makefile                        # Groups common development commands.
└── README.md                       # Introduces the platform and local setup.
```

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
