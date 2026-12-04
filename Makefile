.PHONY: demo up down migrate test check schema module hooks
up:
	docker compose up -d --build
down:
	docker compose down
migrate:
	docker compose exec backend python manage.py migrate
test:
	cd backend && pytest -q
	cd ai-service && pytest -q
check:
	bash scripts/check.sh
schema:
	cd backend && python manage.py spectacular --file ../contracts/openapi/schema.yaml
module:
	python scripts/new_module.py $(name)
hooks:
	pre-commit install
demo:
	docker compose exec backend python manage.py bootstrap_hrms --admin-password 'Admin@12345' --demo
