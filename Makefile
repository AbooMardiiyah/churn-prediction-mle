.DEFAULT_GOAL := help

COMPOSE ?= docker compose

.PHONY: help start stop build lock status logs build-native start-native build-experiments

help:
	@printf '%s\n' \
	  'make start   Build and start the frontend and API in the background' \
	  'make stop    Stop both services' \
	  'make build   Build images without starting services' \
	  'make lock    Regenerate pinned Docker dependencies (requires uv)' \
	  'make build-native       Build the smaller native API without starting it' \
	  'make start-native       Opt in to the native API with the existing UI' \
	  'make build-experiments  Build both optional size experiments' \
	  'make status  Show service status, including stopped containers' \
	  'make logs    Follow frontend and API logs (Ctrl+C to exit)'

start:
	$(COMPOSE) up -d --build api frontend
	@printf '%s\n' 'Frontend: http://localhost:8501' 'API docs: http://localhost:8000/docs'

stop:
	$(COMPOSE) stop frontend api

build:
	$(COMPOSE) build api frontend

lock:
	python3 scripts/lock_runtime.py

build-native:
	$(COMPOSE) -f compose.yaml -f compose.native.yaml build api

start-native:
	$(COMPOSE) -f compose.yaml -f compose.native.yaml up -d --wait api frontend

build-experiments:
	$(COMPOSE) -f compose.experiments.yaml build

status:
	$(COMPOSE) ps -a api frontend

logs:
	$(COMPOSE) logs --follow --tail 100 api frontend
