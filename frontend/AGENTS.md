# Frontend rules (see root AGENTS.md first)
- Data fetching with TanStack Query hooks + `apiFetch` from `@platform/api-client`. No fetch calls in components.
- Reusable UI goes in `packages/ui`, not inside a feature. Forms: validate with zod schemas in `features/<m>/src/schemas`.
- Reference feature: `features/pmg`.
