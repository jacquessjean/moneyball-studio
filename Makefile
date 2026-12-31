PYTHON  := .venv/Scripts/python.exe
DB_EXEC := docker exec moneyball_db psql -U postgres -d football

# transformation.py connects from the host, not from inside the compose network
export DB_HOST := localhost
export DB_PORT := 5432

.PHONY: reset db-up ingest up reload frontend

## Full reset: wipe the DB volume, recreate schema, repopulate, rebuild backend + frontend
reset:
	docker compose down -v
	$(MAKE) db-up
	$(MAKE) ingest
	$(MAKE) up

## Start a fresh DB and wait until it is healthy (schema.sql runs on first boot)
db-up:
	docker compose up -d --wait db

## Populate the DB from the CSVs
ingest:
	$(PYTHON) ingest/transformation.py

## Build + start backend and frontend
up:
	docker compose up -d --build backend frontend

## CSV data changed (schema unchanged): truncate tables and reload
reload:
	$(DB_EXEC) -c "TRUNCATE players, player_season_stats, clubs, leagues, countries, player_alternate_positions RESTART IDENTITY CASCADE;"
	$(MAKE) ingest

## Frontend code changed: rebuild + restart frontend only
frontend:
	docker compose up -d --build frontend
