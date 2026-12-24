.PHONY: run stop restart db configure configure-seed clean seed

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
	@if [ ! -e .env ]; then \
		password=$$(openssl rand -hex 24) && \
		(umask 077; sed "s/^POSTGRES_PASSWORD=.*/POSTGRES_PASSWORD=$$password/" .env.example > .env); \
	fi
configure-seed:
	@if [ -f database/seed.example.sql ]; then cp -n database/seed.example.sql database/seed.sql; else touch database/seed.sql; fi
clean:
	docker compose down -v
seed:
	docker compose exec -T database psql -v ON_ERROR_STOP=1 -U $(POSTGRES_USER) -d $(POSTGRES_DB) < database/seed.sql