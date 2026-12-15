# Frontend (React + TypeScript, pnpm workspace)

## See it running (two terminals)
```bash
# 1) backend (from /backend), once: migrate + demo data, then serve
python manage.py migrate
python manage.py bootstrap_hrms --admin-password 'Admin@12345' --demo
python manage.py runserver                     # http://localhost:8000

# 2) frontend (from /frontend)
npm i -g pnpm                                  # once
pnpm install
pnpm dev                                       # http://localhost:5173
```
Vite proxies `/api` to `localhost:8000`, so there is nothing to configure.
Sign in with `emp1`, `manager1`, `hr1` or `admin` (password `Demo@12345`; admin: `Admin@12345`).
The menu changes with the role: employees get self-service, managers also get approvals and their team,
HR/Admin also get payroll, recruitment and settings.

## Layout
- `apps/web`: the shell (login, top bar, lazy-loaded modules).
- `features/hrms`: the HRMS screens (`pages/`), data hooks (`api.ts`), types (`types.ts`).
- `packages/ui`: design system (`styles.css` + components such as the leave `BalanceRuler`).
- `packages/auth`: token handling (sessionStorage + silent refresh) and `useAuth()`.
- `packages/api-client`: `apiFetch` with auth header, refresh-on-401 and readable errors.

## Commands
`pnpm dev` | `pnpm typecheck` | `pnpm build` | `pnpm gen:api` (regenerate API types from `contracts/openapi/schema.yaml`)

## Notes
- The UI hides what a role cannot use, but the API enforces every rule. Never rely on the UI for security.
- Fonts load from Google Fonts with a system-font fallback. Self-host IBM Plex for offline/air-gapped use.
- ASMEP design rule: use one font (IBM Plex Sans) across the whole application, with a fallback to system fonts.
