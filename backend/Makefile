.PHONY: build up down stop-relay test check

RELAY_PORT := 5055
RELAY_PID := .relay.pid

build:
	docker compose build

# On a Mac with Xcode this also starts the relay that shows notifications in the
# iOS simulator. The relay and the backend share a token that is new on every start.
up: stop-relay
	@if command -v xcrun >/dev/null 2>&1; then \
		export SIMULATOR_PUSH_RELAY_TOKEN=$$(openssl rand -hex 16); \
		PORT=$(RELAY_PORT) nohup python3 notify.py >.relay.log 2>&1 & \
		echo $$! >$(RELAY_PID); \
		export SIMULATOR_PUSH_RELAY_URL=http://host.docker.internal:$(RELAY_PORT)/notify; \
		docker compose up --build; \
	else \
		docker compose up --build; \
	fi

down: stop-relay
	docker compose down

stop-relay:
	@if [ -f $(RELAY_PID) ]; then \
		kill "$$(cat $(RELAY_PID))" 2>/dev/null || true; \
		rm -f $(RELAY_PID); \
	fi

# Runs in a container, so it needs nothing but Docker.
test:
	docker compose run --rm --build -w /app web pytest

check:
	uv run ruff check src tests notify.py docker
	uv run ruff format --check src tests notify.py docker
	MYPYPATH=src uv run mypy src tests
	uv run pip-audit
