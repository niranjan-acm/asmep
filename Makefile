export PATH := $(CURDIR)/backend/.venv/bin:$(PATH)
.DEFAULT_GOAL := up

.PHONY: restore
restore:
	bash scripts/restore-full.sh "$(ARCHIVE)"

.PHONY: backup verify-backup
backup:
	bash scripts/backup-full.sh
verify-backup:
	bash scripts/verify-backup.sh "$(ARCHIVE)"

.PHONY: agent-check demo up down migrate test check schema module hooks setup-linux verify-linux deploy backup-source
setup-linux:
	bash scripts/setup-linux.sh
verify-linux:
	bash scripts/verify-environment.sh
deploy:
	bash scripts/deploy.sh
backup-source:
	bash scripts/backup-source.sh "$(BACKUP_DIR)"
up:
	docker compose up -d --build
down:
	docker compose down
migrate:
	docker compose exec backend python manage.py migrate
test:
	cd backend && pytest -q
	cd ai-service && .venv/bin/python -m pytest -q
check:
	bash scripts/check.sh
schema:
	cd backend && python manage.py spectacular --file ../contracts/openapi/schema.yaml
module:
	python scripts/new_module.py $(name)
agent-check:
	python3 -m unittest discover -s scripts -p "test_agent*.py"
hooks:
	bash scripts/setup-agents.sh
demo:
	docker compose exec backend python manage.py bootstrap_hrms --admin-password 'Admin@12345' --demo
