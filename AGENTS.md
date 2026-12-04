# AGENTS.md: universal instructions for AI coding agents
(Read by Codex, Cursor, GitHub Copilot, Windsurf, Aider, Gemini CLI and others. Claude Code reads CLAUDE.md, which imports this file.)

## What this repo is
Multi-tenant engineering-company platform: HRMS, PMG (project management), Procurement and an engineering
discipline engine (Architecture, Electrical, Structural, Mechanical, Plumbing).
Stack: Django modular monolith (`backend/`), React + TypeScript pnpm workspace (`frontend/`),
FastAPI AI chatbot (`ai-service/`), contracts in `contracts/`.

## Commands (run before declaring any task done)
- `make check`: lint + module boundaries + migration check + all tests (the definition of done)
- Backend: `cd backend && pytest -q`, `ruff check . && ruff format .`, `lint-imports`
- Frontend: `cd frontend && pnpm typecheck`
- After ANY API change: `make schema` and commit `contracts/openapi/schema.yaml`
- New module: `make module name=<name>` (never create module folders by hand)

## Architecture rules (hard rules, CI enforces most)
1. Shared package is `kernel/` (NOT `platform/`: it would shadow the stdlib).
2. `kernel` never imports `modules`. Modules never import each other. Cross-module needs go through
   the other module's `interfaces.py` (ID-based, no model objects) or domain events (`kernel.events`).
3. Layering inside a module: `api/` (thin) -> `services/` (writes + business rules) and `selectors/`
   (reads) -> `models/`. No business logic in views, serializers or models.
4. Every business model inherits `TenantOwnedModel` (tenant-scoped manager, fail-closed). Use `SoftDeleteModel`
   for records that must never be hard-deleted. Never use `all_objects` outside admin/migrations.
5. Every business API view starts with `TenantScopedMixin`.
6. Every state change calls `record_audit(...)`. Cross-module side effects use `publish(...)` (transactional outbox).
7. Event handlers (`@subscribe`) must be idempotent. Event names: `<module>.<entity>.<verb>.v<N>`.
8. Never edit an existing migration. Create a new one. Migrations must be backward-compatible.
9. The disciplines (architecture, electrical, ...) are CONFIG on top of one shared engine; they must not import each other.
10. Frontend: features depend on `packages/*` only, never on each other. Each feature default-exports its root component.
    `packages/api-client/src/generated/` is generated: never edit.
11. AI service calls Django APIs with the user's bearer token; it never reads the database. Write tools need confirmation.

## Conventions
- Python 3.12, type hints, ruff (line length 100). TypeScript strict. Conventional commits: `feat(pmg): ...`.
- Tests live next to the module (`modules/<m>/tests/`). Add a service test + an API test for each new feature.
- Secrets only via env vars. Never commit `.env`.

## Do NOT
- Do not add dependencies without saying why. Do not disable lint rules to pass CI.
- Do not use `--no-verify`, force-push, or run destructive DB commands.
- Do not create a new top-level folder or microservice without an ADR in `docs/adr/`.
