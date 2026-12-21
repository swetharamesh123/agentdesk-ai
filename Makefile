.PHONY: setup dev api web mcp test evals build docker-up docker-down

setup: ## Install backend venv + frontend deps
	python3 -m venv .venv
	.venv/bin/pip install -r services/agent-api/requirements-dev.txt
	.venv/bin/pip install -r services/mcp-server/requirements.txt
	cd apps/web && npm ci

api: ## Run FastAPI agent API on :8000
	cd services/agent-api && ../../.venv/bin/uvicorn app.main:app --reload --port 8000

web: ## Run Next.js web app on :3000
	cd apps/web && npm run dev

mcp: ## Run MCP server (stdio, for Claude Desktop / Cursor)
	.venv/bin/python services/mcp-server/server.py

mcp-http: ## Run MCP server over streamable HTTP on :8001
	.venv/bin/python services/mcp-server/server.py --transport streamable-http --port 8001

dev: ## Print the two commands to run in separate terminals
	@echo "Terminal 1: make api"
	@echo "Terminal 2: make web"
	@echo "Then open http://localhost:3000"

test: ## Backend tests + frontend lint/typecheck/unit tests
	cd services/agent-api && ../../.venv/bin/python -m pytest tests -q
	cd apps/web && npm run lint && npm run typecheck && npm test

evals: ## Run the 48-case eval suite with CI gate
	cd services/agent-api && ../../.venv/bin/python -m app.evals_cli --min-pass-rate 0.85

build: ## Frontend production build
	cd apps/web && npm run build

docker-up: ## Full stack via Docker Compose (web+api+mcp+postgres)
	docker compose up --build

docker-down:
	docker compose down
