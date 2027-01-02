# ASMEP technology stack

## Documentation review checkpoint

The frontend manifest pins pnpm 9.12.0. Feature manifests were found for
HRMS, PMG, Procurement and Disciplines. The backend Ruff configuration uses
a 120-character line limit and py311 syntax target. The root conventions
specify Python 3.12 and a 100-character line limit. Resolve this difference
before changing tooling. No configuration was changed in this review.

The [AI service guide](ai-agents.md) describes current keyword routing.
The earlier version inventory below is historical. Installed dependencies,
lockfile resolutions and deployed versions were not rechecked.

Reviewed 18 December 2026. This inventory covers first-party source, manifests, the frontend lockfile, configuration and contracts. Python ranges are dependency requirements. Frontend versions are lockfile resolutions. Docker tags describe configured images. Installed versions, running services and deployment state were outside this review.

## How the components fit together

The React web app calls Django REST endpoints through the shared API client. Django owns business data and tenant access. The separate FastAPI service calls Django with the user's bearer token. Celery handles background work. The [transactional outbox](../backend/kernel/events/publisher.py) records domain events for [dispatch](../backend/kernel/events/dispatcher.py).

## Web application

The [pnpm workspace](../frontend/pnpm-workspace.yaml) contains the web shell, HRMS, PMG, Procurement and Disciplines features, plus shared UI, authentication and API packages. See the [web manifest](../frontend/apps/web/package.json) and [lockfile](../frontend/pnpm-lock.yaml).

| Technology | Purpose |
| --- | --- |
| React and React DOM 18.3.1 | Components and browser rendering |
| TypeScript 5.9.3 | [Strict type checking](../frontend/tsconfig.base.json) |
| React Router DOM 6.30.6 | Client-side routing |
| TanStack React Query 5.108.4 | Server data fetching and caching |
| Zod 3.25.76 | Validation in [HRMS](../frontend/features/hrms/package.json) |
| CSS and shared React components | [UI styles](../frontend/packages/ui/src/styles.css) |
| Browser Fetch and Web Storage | [HTTP client](../frontend/packages/api-client/src/index.ts), [auth session](../frontend/packages/auth/src/index.tsx) and [login page](../frontend/apps/web/src/app/LoginPage.tsx) |
| Node.js, pnpm 9.12.0, Vite 5.4.21, React plugin 4.7.0 | Development, workspace management and builds. The [project README](../README.md) recommends Node.js 20. |
| Prettier 3.10.1 | Formatting |

## Django backend and contracts

See [runtime requirements](../backend/requirements/base.txt), [settings](../backend/config/settings/base.py) and the [backend image](../backend/Dockerfile).

| Technology | Purpose |
| --- | --- |
| Python 3.12 slim, Django >=5.1 and <5.3 | Modular monolith, ORM, migrations, admin, authentication and tenant-owned models |
| Django REST Framework >=3.15 | HTTP APIs and permissions |
| Simple JWT >=5.3 and Django sessions | JWT and session authentication |
| django-cors-headers >=4.4, django-environ >=0.11 | Cross-origin requests and environment configuration |
| Gunicorn >=22 | WSGI server in the image. Local Compose overrides it with the Django development server. |
| drf-spectacular >=0.27, OpenAPI 3.0.3 | [REST API schema](../contracts/openapi/schema.yaml) |
| openapi-typescript 7.13.0 | [Client generation script](../frontend/packages/api-client/package.json) produces [TypeScript declarations](../frontend/packages/api-client/src/generated/schema.d.ts) from OpenAPI |
| JSON Schema 2020-12 | [Versioned project-created event contract](../contracts/events/pmg.project.created.v1.json) |

## Data, jobs and local infrastructure

[Docker Compose](../docker-compose.yml) defines the backend, worker, scheduler, database, Redis, MinIO and AI service. Starting the backend via Compose invokes migrations before starting the development server.

| Technology | Configuration and status |
| --- | --- |
| PostgreSQL 16, Psycopg >=3.2 | Compose uses `pgvector/pgvector:pg16`. The image includes vector support. Extension activation and vector queries have not been verified. |
| SQLite | Fallback database URL in Django base settings. |
| Redis 7 Alpine, Celery >=5.4 | Redis is the configured broker and result backend. Compose separates the worker and Celery Beat scheduler. See [event tasks](../backend/kernel/events/tasks.py). |
| Local media, MinIO, boto3 >=1.34 | Django base settings specify a local media directory. Compose provides MinIO and requirements include boto3. No active S3 media integration was identified. |

## AI service

[Requirements](../ai-service/requirements.txt) and the [container image](../ai-service/Dockerfile) specify Python 3.12 slim, FastAPI >=0.115, Uvicorn >=0.30, HTTPX >=0.27 and pydantic-settings >=2.4. The service uses Pydantic models and an [HTTPX Django client](../ai-service/app/clients/django_client.py).

The [orchestrator](../ai-service/app/agents/orchestrator.py) uses keyword routing to list projects. LLM tool calling and the [document ingestion and retrieval pipeline](../ai-service/app/rag/README.md) are planned. No active LLM provider or embedding model was identified.

## Quality and maintenance

- [Backend development requirements](../backend/requirements/dev.txt) include pytest >=8, pytest-django >=4.8, Ruff >=0.6, Import Linter >=2 and pre-commit >=4 and <5. The AI service also declares pytest and Ruff.
- Both [backend](../backend/pyproject.toml) and [AI](../ai-service/pyproject.toml) target Python 3.11 syntax in Ruff. Their container images use Python 3.12.
- The [Makefile](../Makefile) defines project workflows. The [frontend manifest](../frontend/package.json) defines workspace tooling. See [owner controls](../AGENTS.md) before any execution.
- Refresh this page when dependencies, lockfiles, service images, contracts or storage settings change. Check actual imports and configuration before marking a planned integration as active. Update the review date and [work log](memory/WORKLOG.md).
