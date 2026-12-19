# Getting started

See the [technology stack](TECH-STACK.md) for versions, service responsibilities and planned integrations.

## Run locally
    cp .env.example .env
    make up            # postgres, redis, minio, backend, worker, beat, ai-service
    cd frontend && pnpm install && pnpm dev     # http://localhost:5173
    # or without Docker for the backend:
    cd backend && pip install -r requirements/dev.txt && python manage.py migrate && pytest

Create a tenant + user (shell): see `backend/conftest.py` fixtures, or use the Django admin.

## Daily commands
    make check         # the single definition-of-done gate (lint, boundaries, migrations, tests)
    make schema        # regenerate contracts/openapi/schema.yaml after API changes
    make module name=quality   # scaffold + wire a new backend module

## Build order
1. Week 1: run the stack, read AGENTS.md, create tenant/users, hit /api/docs/.
2. Weeks 2-4: kernel hardening (RBAC roles, JWT refresh, file upload to S3, notifications, workflow engine).
3. Then HRMS + PMG (copy the pmg module pattern), then discipline engine models, then procurement.
4. AI: HR/policy RAG first, then read-only project tools, then write tools with confirmation.
