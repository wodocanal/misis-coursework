.PHONY: run stop restart db configure clean seed

-include .env

run:
	docker compose up -d
stop:
	docker compose down
restart:
	docker compose restart
db:	
	docker compose exec database psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)
configure:
	cp .env.example .env
configure-seed:
	cp -n database/seed.example.sql database/seed.sql
clean:
	docker compose down -v
seed:
	docker compose exec -T database psql -v ON_ERROR_STOP=1 -U $(POSTGRES_USER) -d $(POSTGRES_DB) < database/seed.sql