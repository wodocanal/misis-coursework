include .env

run:
	docker compose up -d
stop:
	docker compose down
restart:
	docker compose restart
db:	
	docker compose exec db psql -U $(POSTGRES_USER) -d $(POSTGRES_DB)
configure:
	cp .env.example .env
clean:
	docker compose down -v