.PHONY: api test validate-data db-up db-down

api:
	cd backend && uvicorn app.main:app --reload

test:
	cd backend && pytest

validate-data:
	python scripts/validate_sample_data.py

db-up:
	docker compose up -d postgres

db-down:
	docker compose down
