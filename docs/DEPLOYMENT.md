# Linux deployment runbook

Use Docker Engine and Compose v2 with support for `up --wait`. Run from the root.
The deployment file is standalone. Development `make up` uses a different database,
bind mounts source, publishes development ports and applies migrations automatically.

## Prepare once

- Run `bash scripts/verify-environment.sh --docker`. Provision DNS, HTTPS and a trusted
  reverse proxy on the host. Forward the public host name and HTTPS requests to
  `127.0.0.1:8080`. Redirect HTTP to HTTPS at the edge. Allow uploads up to 12 MiB
  and API requests lasting 100 seconds. Never expose the internal HTTP listener directly.
- In a private directory outside the checkout create a mode 0600 file with the following
  keys. Use a plain DNS name without scheme or port. Use a long random URL-safe database
  password containing only letters, digits, hyphens and underscores. Quote literal values
  using Compose env-file rules. Preserve the Django key on restore.
- Keep the deployment shell free of conflicting exported variables. They override the file.
  Changing a password in the file does not rotate an initialized PostgreSQL password.

```text
ASMEP_HOST=your.actual.domain
ASMEP_PORT=8080
SECRET_KEY=
POSTGRES_PASSWORD=
```

The blank secrets must be supplied. The compose project is `asmep-deploy`. It uses
PostgreSQL 16 with pgvector, database and user `asmep`, Redis 7, persistent pgdata,
media and broker volumes, Gunicorn, Celery worker, beat and a built Vite app on Nginx.
Review database role privileges and restrict Docker access before public rollout.
Raw media URLs are blocked. Test authenticated download routes. Django admin/static
hosting and a public AI gateway are outside this configuration.

## First start or restore

The following commands are for the owner. Keep traffic closed while restoring.
Use a fresh project host or verify the named volumes before initializing anything.

```bash
export ASMEP_ENV_FILE=/secure/asmep/deploy.env
stack=(docker compose -p asmep-deploy --env-file "$ASMEP_ENV_FILE" -f docker-compose.deploy.yml)
"${stack[@]}" config --quiet
"${stack[@]}" build
"${stack[@]}" up -d --wait db redis
```

For a move, follow [the restore procedure](BACKUP-RESTORE.md) here. Check the correct
database and media before migrations. For a new installation, start with an empty database.

```bash
"${stack[@]}" run --rm --no-deps backend python manage.py migrate --plan
```

Review the plan and backup first. When approved, the owner applies it.

```bash
"${stack[@]}" run --rm --no-deps backend python manage.py migrate
bash scripts/deploy.sh
```

Provision the first tenant and administrator through the reviewed owner workflow.
For a restored tenant use its existing accounts. Check role grants and navigation before
applying any menu updates. The deployment never creates demo users.

## Repeat deployments

With ASMEP_ENV_FILE exported, `bash scripts/deploy.sh` builds, starts dependencies, runs
Django deployment checks, stops on pending migrations and starts services with readiness
checks. Review any Django warnings. The script does not back up, restore or migrate data.
It cannot verify whether an empty database was the intended target. Schedule downtime for
schema changes and stop old writers before applying them.

The optional AI profile uses `COMPOSE_PROFILES=ai` and accepts AI_LLM_PROVIDER and
AI_LLM_API_KEY. Its Django client calls the public HTTPS origin. Check DNS and certificate
trust from the container. No provider key is needed for the default stack. The current
deployment uses local media. MinIO data, if present, needs its own restore and integration.
Offer email stays disabled. The included development services are separate.

## Acceptance and rollback

Check `"${stack[@]}" ps`, the public HTTPS page and a real API login. Verify the correct
tenant, employee counts, protected downloads, uploads, offer preview, Word output, resume
extraction, permissions and a controlled worker job. Check both migrations and API/client
compatibility. Verify only one beat scheduler is running. Review logs privately.
If health checks fail, verify host settings, proxy headers, volume ownership (backend UID
10001), free space, credentials and container logs. Keep the previous release and a tested
matching restore set. Roll back code only when compatible with the schema. Otherwise restore
into a separate environment and switch traffic after verification. Never remove volumes to
troubleshoot startup.
