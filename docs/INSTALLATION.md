# ASMEP Linux setup

**Moving an existing SQLite installation?** Follow the [standalone restore guide](BACKUP-RESTORE.md#standalone-restore).
Install GnuPG and the native prerequisites below first. The restore wrapper runs
`scripts/setup-linux.sh` from the recovered project. Skip fresh database initialization
and demo seeding. Use `--resume` with the archive and the same target after a setup failure.

Choose native development below or the [standalone deployment](DEPLOYMENT.md).
Review [backup and restore](BACKUP-RESTORE.md) before starting on existing data.
Run commands from the project root. The owner provisions services and operates databases.

## Native development on Ubuntu or Debian

1. Run `bash scripts/setup-linux.sh --packages`. Review and run the two printed commands
   with the machine administrator. They install Python tooling, Poppler, Writer, fonts,
   build libraries, Make, curl and certificates. Include the matching venv and development
   packages if you use a different Python interpreter.
2. Install Node 22 and pnpm 9.12.0 with your normal toolchain. For a user-managed Node
   install, `npm install --global pnpm@9.12.0` is one option. GNU tar, gzip and sha256sum
   are needed for backups. Provide PostgreSQL 16 with pgvector and Redis 7 for service parity.
   Install a matching PostgreSQL client for dumps or sqlite3 for SQLite backups.
3. Run `bash scripts/setup-linux.sh` as your normal user. To choose a specific interpreter
   set `PYTHON=python3.12` for setup and verification. Package downloads need network access.
   The script reuses existing venv directories. Use a fresh checkout when changing Python
   versions. It does not provision databases, copy secrets or start servers.
4. Create a private root `.env`. Preserve original secrets on restore. In a full checkout
   use the reviewed example if available. For native development set the following keys.

| Variable | Native development |
| --- | --- |
| SECRET_KEY | Strong persistent Django key, unique to this environment |
| DJANGO_SETTINGS_MODULE | config.settings.local |
| DEBUG | true for local development only |
| ALLOWED_HOSTS | localhost,127.0.0.1 |
| CORS_ALLOWED_ORIGINS | http://localhost:5173 |
| DATABASE_URL | postgresql://USER:PASSWORD@localhost:5432/DB or an explicit SQLite URL |
| REDIS_URL | redis://localhost:6379/0 |
| HRMS_ENCRYPT_SENSITIVE_DATA | true |
| HRMS_OFFER_EMAIL_ENABLED | 0 |

Encode URL credentials. Django reads the root file. Export DJANGO_SETTINGS_MODULE in the
shell when switching settings. Without DATABASE_URL, base settings fall back to
`backend/db.sqlite3`. SQLite cannot reproduce PostgreSQL row locking tests.
The separate AI process reads its own working directory's `.env` or exported
`AI_DJANGO_BASE_URL`, `AI_LLM_PROVIDER` and `AI_LLM_API_KEY`. Use the backend HTTP origin
for local development. Keep secrets out of Vite variables.

5. For a fresh database only, review the plan and apply migrations. For a restore, load
   the consistent data set first. Use the existing tenant, accounts and file paths.

```bash
bash scripts/verify-environment.sh
cd backend
.venv/bin/python manage.py check
.venv/bin/python manage.py migrate --plan
.venv/bin/python manage.py migrate
.venv/bin/python manage.py runserver
```

Use separate terminals from the root for enabled services.

```bash
cd frontend && pnpm dev
cd backend && .venv/bin/celery -A config worker -l info
cd backend && .venv/bin/celery -A config beat -l info
cd ai-service && .venv/bin/uvicorn app.main:app --port 8100
```

Open http://localhost:5173 and check http://localhost:8000/health/ and the optional
http://localhost:8100/health. Vite proxies API and media to localhost:8000. Keep a single
beat scheduler per environment. For new tenants review `manage.py help bootstrap_hrms`
and `manage.py help seed_navigation` before provisioning. Never run demo setup on restored data.

## Reproducibility and checks

- The source machine reported Python 3.14.4, Node 26.14.0, pnpm 9.12.0, Poppler 26.01.0
  and LibreOffice 26.2.7.3. Images use Python 3.12 and Node 22. Test image builds separately.
- Backend runtime uses `backend/requirements/base.txt` and development adds `dev.txt`.
  `current-linux.txt` records the observed backend environment for diagnosis. Dependency
  ranges, system packages and image tags may resolve differently on future installations.
- The AI environment uses `ai-service/requirements.txt`. Use its interpreter for AI tests.
  Native setup can be resumed with the individual setup-backend, setup-frontend and
  setup-ai-service scripts. Frontend installation uses a frozen pnpm lockfile.
- After API changes the owner runs `make schema` then `cd frontend && pnpm gen:api`.
  Run tests against isolated test settings only. Check PostgreSQL concurrency separately.
- Missing PDFs or broken fonts require checking `pdftotext -v`, `libreoffice --version`,
  `fc-match "Liberation Sans"`, an isolated writable temporary directory and template availability.
  Use the service account to check runtime permissions. OCR remains disabled.
