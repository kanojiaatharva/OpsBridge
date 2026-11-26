.PHONY: api test validate-data frontend-install frontend-dev frontend-build db-up db-down

api:
	cd backend && uvicorn app.main:app --reload

test:
	cd backend && pytest

validate-data:
	python scripts/validate_sample_data.py

frontend-install:
	cd frontend && npm install

frontend-dev:
	cd frontend && npm run dev

frontend-build:
	cd frontend && npm run build

db-up:
	docker compose up -d postgres

db-down:
	docker compose down
