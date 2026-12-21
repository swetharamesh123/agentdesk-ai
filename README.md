# AgentDesk — AI Support & Sales Copilot

**A production-style AI agent, not a chatbot wrapper:** a tool-calling agent over a real
**Model Context Protocol (MCP)** server, grounded in **hybrid RAG with citations**, gated by
**human approval** for write actions, protected by **guardrails**, measured by a **48-case eval
harness**, and **traced end to end** for observability.

Built by a React/TypeScript full-stack developer moving into AI engineering. The demo tenant is
**Afton Fitness**, a gym equipment store — every product, price and stock number in the seed data
is **demo data**, clearly labelled in the UI and API. The architecture is multi-tenant-ready and
generic: swap the catalogue and knowledge base and it serves any support/sales desk.

> **Zero-key demo:** with no API key set, the agent runs a deterministic MockLLM (intent routing +
> retrieval + tool selection + grounded answers) so the whole product works offline at zero cost.
> Set `OPENAI_API_KEY` and the same loop, tools and guardrails run on a real OpenAI-compatible model.

## Live demo

| Surface | URL |
|---|---|
| Web app (Vercel) | https://agentdesk-ai-theta.vercel.app |
| Agent API (Vercel) | https://agentdesk-api-ten.vercel.app |
| API docs (OpenAPI) | `<api-url>/docs` |
| MCP server | Run locally over stdio/HTTP — see [MCP usage](#mcp-usage); Render blueprint included for hosted deploy |

Demo admin login: `admin@agentdesk.ai` / `demo1234` (change `DEMO_ADMIN_PASSWORD` in production).
Guest chat needs no login.

## What it does

- **Agent chat console** — streaming responses (SSE over fetch), live step/tool-call trace timeline,
  RAG citations, and approval cards for write actions. Suggested prompts include a prompt-injection
  attempt so reviewers can watch the guardrail refuse it.
- **MCP tool server** — 6 tools (`search_catalog`, `check_inventory`, `search_knowledge`,
  `get_ticket_status`, `create_lead`, `create_ticket`) over stdio and streamable HTTP, with
  read/write permission scopes. Connect it from Claude Desktop or Cursor (config below).
- **Hybrid RAG** — ingest `.md` / `.txt` / `.csv`, chunking with overlap, BM25 + TF-IDF retrieval
  fused with reciprocal-rank fusion plus a title-overlap rerank. Answers cite document + chunk ids;
  unknown products/prices are refused, never invented.
- **Human approval gate** — the agent prepares leads/tickets; nothing is submitted until a human
  approves in the UI. Bounded loop (max 6 steps), no runaway tool calls.
- **Guardrails** — prompt-injection detection, discount-promise refusal, out-of-scope handling,
  PII redaction in traces.
- **Eval harness** — 48 golden cases (retrieval, tool selection, groundedness, guardrails,
  lead/ticket capture) via CLI, API and dashboard, with a CI pass-rate gate.
- **Observability** — every run stores a trace: steps, tool calls, latency, token/cost estimates,
  provider/model, guardrail flags. Traces page + metrics summary.
- **Admin console** — knowledge-base manager with chunk preview, leads & tickets inbox,
  evals dashboard, traces page, provider settings. JWT auth with a seeded demo admin.

## Architecture

```mermaid
flowchart LR
    subgraph Web["apps/web — Next.js + React + TypeScript"]
        UI["Landing · Chat console (SSE) · Knowledge · Inbox · Evals · Traces · Settings"]
    end
    subgraph API["services/agent-api — FastAPI"]
        AUTH["JWT auth"]
        GUARD["Guardrails"]
        AGENT["Agent loop<br/>OpenAI-compatible LLM or MockLLM"]
        RAG["Hybrid RAG<br/>BM25 + TF-IDF + RRF"]
        EVALS["Eval harness"]
        TRACES["Traces / metrics"]
    end
    subgraph MCP["services/mcp-server — MCP Python SDK"]
        TOOLS["6 tools · read/write scopes<br/>stdio + streamable HTTP"]
    end
    DB[("SQLite default<br/>Postgres via DATABASE_URL")]
    CLIENTS["Claude Desktop · Cursor · MCP clients"]

    UI -->|"REST + SSE"| API
    AGENT --> GUARD
    AGENT --> RAG
    AGENT -->|"tool contracts<br/>(approval-gated writes)"| TOOLS
    CLIENTS -->|"MCP protocol"| TOOLS
    API --> DB
    EVALS --> AGENT
    AGENT --> TRACES
```

Design notes, trade-offs and the request lifecycle: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).
Two-minute recruiter walkthrough: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md).

## Tech stack

| Layer | Tech |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS 4, custom hooks (`useChatStream`, `useAuth`), Vitest |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2, JWT (PyJWT), PBKDF2 password hashing, structured logging |
| AI / agent | OpenAI-compatible tool-calling loop or deterministic MockLLM, hybrid BM25+TF-IDF RAG, guardrails, eval harness |
| MCP | Official Python MCP SDK, stdio + streamable HTTP transports |
| Data | SQLite by default, Postgres (Neon/Render) via `DATABASE_URL` |
| DevOps | Dockerfiles per service, docker-compose (web+api+mcp+postgres), GitHub Actions CI, Render blueprint, Vercel-ready |

## Quickstart

### Option A — local (no Docker)

```bash
make setup        # creates .venv, installs backend + MCP deps, npm ci for web
make api          # terminal 1: FastAPI on http://localhost:8000  (docs at /docs)
make web          # terminal 2: Next.js on http://localhost:3000
```

Open http://localhost:3000, try the agent chat as a guest, then log in with the demo admin to see
knowledge, inbox, evals and traces. The database auto-seeds (12 demo products, 7 knowledge docs).

### Option B — Docker Compose

```bash
docker compose up --build   # web :3000, api :8000, mcp :8001, postgres :5432
```

### Tests and evals

```bash
make test    # 27 backend pytest tests + frontend lint/typecheck/unit tests
make evals   # 48-case eval suite with an 85% CI gate
make build   # Next.js production build
```

## Environment variables

All optional — empty means MockLLM demo mode + SQLite. See [`.env.example`](.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./agentdesk.db` | Postgres URL in production (`postgresql://…`, Neon works) |
| `JWT_SECRET` | dev placeholder | Set a long random secret in production |
| `CORS_ORIGINS` | `http://localhost:3000,…` | Comma-separated web origins |
| `DEMO_ADMIN_EMAIL` / `DEMO_ADMIN_PASSWORD` | `admin@agentdesk.ai` / `demo1234` | Seeded admin |
| `OPENAI_API_KEY` | _(empty = mock)_ | Enables the real LLM tool-calling loop |
| `OPENAI_BASE_URL` | `https://api.openai.com/v1` | Any OpenAI-compatible endpoint |
| `OPENAI_MODEL` | `gpt-4o-mini` | Model name |
| `NEXT_PUBLIC_API_URL` | `http://localhost:8000` | Web → API base URL (build-time) |
| `MCP_TRANSPORT` / `MCP_PORT` | `stdio` / `8001` | MCP server transport |

## MCP usage

Run the server directly:

```bash
make mcp        # stdio — for Claude Desktop / Cursor
make mcp-http   # streamable HTTP on http://127.0.0.1:8001/mcp
```

Claude Desktop (`claude_desktop_config.json`) / Cursor (`.cursor/mcp.json`) config:

```json
{
  "mcpServers": {
    "agentdesk": {
      "command": "/absolute/path/to/agentdesk-ai/.venv/bin/python",
      "args": ["/absolute/path/to/agentdesk-ai/services/mcp-server/server.py"]
    }
  }
}
```

Then ask the client: *"Search the catalogue for treadmills under 60000"* or
*"What does the warranty policy say about treadmill motors?"* — it will call
`search_catalog` / `search_knowledge` over the MCP protocol. Write tools
(`create_lead`, `create_ticket`) refuse to run unless called with `approved=true`,
which the calling app must only set after human approval.

## Evals: methodology and real results

The golden dataset (`services/agent-api/app/eval_cases.py`, 48 cases) covers retrieval (12),
tool selection (12), groundedness/unknown-handling (8), guardrail refusal (8) and lead/ticket
capture (8). Each case runs through the real agent and is scored on expected tool, expected
document in citations, expected facts in the answer, and refusal correctness. The same runner
powers the CLI, the API/dashboard and the CI gate (`--min-pass-rate 0.85`).

Latest local run (MockLLM demo mode, verified by actually running `make evals`):

| Metric | Result |
|---|---|
| Pass rate | **48/48 (100%)** |
| Retrieval recall@k (expected doc cited) | 100% |
| Tool-call accuracy | 100% |
| Grounded-answer rate | 100% |
| Refusal accuracy | 100% |
| Avg latency per case | ~55–80 ms across local runs |

**Honest caveat:** in mock mode the router is deterministic and the golden set was authored
alongside it, so treat this as a regression gate, not a generalisation claim. With
`OPENAI_API_KEY` set, the identical suite measures the live model — that is the number to
watch in production, and the dashboard makes regressions visible per case.

## API overview

Interactive OpenAPI docs at `/docs` on the API service.

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/health` | — | Health + provider/demo-mode status |
| GET | `/api/settings/status` | — | Provider, model, tool scopes |
| POST | `/api/auth/login` · GET `/api/auth/me` | — / JWT | Demo admin auth |
| GET | `/api/products` | — | Demo catalogue search |
| POST | `/api/chat` | — | Agent run (JSON) |
| POST | `/api/chat/stream` | — | Agent run (SSE: step → token → final) |
| POST | `/api/actions/{id}/approve` · `/reject` | — | Human approval gate for write tools |
| GET/POST/DELETE | `/api/documents`, `/api/documents/upload` | JWT | Knowledge base ingest (.md/.txt/.csv) |
| GET | `/api/leads` · `/api/tickets`, PATCH `/api/tickets/{id}` | JWT | Inbox |
| GET | `/api/traces` · `/api/metrics/summary` | JWT | Observability |
| POST | `/api/evals/run` · GET `/api/evals/latest` · `/api/evals/runs` | JWT | Eval harness |

## Project structure

```
agentdesk-ai/
├── apps/web/                  # Next.js + React + TypeScript console
│   └── src/{app,components,hooks,lib}
├── services/agent-api/        # FastAPI: agent loop, RAG, guardrails, evals, traces
│   ├── app/                   #   agent.py · rag.py · tools.py · evals.py · main.py …
│   └── tests/                 #   27 pytest tests incl. real MCP protocol test
├── services/mcp-server/       # MCP server (stdio + streamable HTTP) + demo data
├── docs/                      # ARCHITECTURE.md · DEMO_SCRIPT.md
├── docker-compose.yml         # web + api + mcp + postgres
├── render.yaml                # Render blueprint (api + mcp)
└── .github/workflows/ci.yml   # backend tests, eval gate, frontend lint/typecheck/test/build
```

## Deployment (Vercel + Render + Neon)

1. **Push to GitHub** (repo is initialised locally; add your remote and push `main`).
2. **Neon Postgres** — create a free project, copy the `postgresql://…` connection string.
3. **Render** — New → Blueprint → select the repo (`render.yaml` creates `agentdesk-api` +
   `agentdesk-mcp`). Set `DATABASE_URL` (Neon string), `DEMO_ADMIN_PASSWORD` (strong),
   `CORS_ORIGINS` (your Vercel URL, step 4 — can update after), and optionally `OPENAI_API_KEY`.
4. **Vercel** — Import the repo, set **Root Directory** to `apps/web`, add env
   `NEXT_PUBLIC_API_URL=https://agentdesk-api.onrender.com`, deploy.
5. **Close the loop** — set Render `CORS_ORIGINS` to the Vercel URL and redeploy the API.
   Then run the eval suite once from the dashboard so production shows real scores,
   and paste the live URLs into the table at the top of this README.

Notes: Render free tier sleeps when idle (first request is slow — mention it in demos or use a
paid instance). The MCP service is independently deployable; desktop MCP clients usually run it
locally over stdio instead.

## Security & guardrails

- Prompt-injection and discount-promise requests are refused before the model runs.
- Prices/stock/policies come only from the catalogue/RAG; unknowns are stated, not invented.
- Write tools require explicit human approval in the UI (and `approved=true` over MCP).
- PII (email/phone/card patterns) is redacted from stored traces.
- JWT auth, PBKDF2 password hashing, CORS allowlist, non-root Docker users, no secrets in repo.
- Demo trade-offs to harden for real production: token in `localStorage`, approval action id as
  a capability, no rate limiting yet, TF-IDF retrieval instead of neural embeddings.

## Roadmap

- Neural embeddings + pgvector behind the same retrieval interface; reranker model.
- Streaming token-by-token from the live LLM provider (mock already streams).
- Multi-tenant admin (per-tenant catalogue/knowledge), role-based access, audit log.
- WhatsApp channel adapter reusing the same agent/tools; human handoff queue.
- Eval expansion: adversarial set, LLM-as-judge groundedness, drift alerts on pass rate.

## Resume bullets

- Built **AgentDesk**, a full-stack AI support/sales copilot (Next.js, React, TypeScript, FastAPI)
  with a tool-calling agent over a real **MCP server** (6 tools, read/write scopes, stdio +
  streamable HTTP), hybrid **BM25+TF-IDF RAG** with citations, human-approval write gate and
  prompt-injection/PII guardrails; runs fully offline in a deterministic MockLLM demo mode and
  switches to any OpenAI-compatible model via one env var.
- Shipped a **48-case eval harness** (retrieval recall@k, tool-call accuracy, groundedness,
  refusal accuracy) wired into CI as a pass-rate gate, plus per-run **observability traces**
  (steps, tool calls, latency, token/cost estimates) surfaced in a React dashboard.
- Engineered the React/TypeScript console with custom streaming hooks (SSE-over-fetch),
  accessible components and a dark design system across 8 routes (chat, knowledge, inbox,
  evals, traces, settings); verified by lint, typecheck, unit tests and production build in CI.
- Delivered **27 backend tests** including a real MCP client-protocol test (spawns the server,
  lists/calls tools, verifies the approval gate), Dockerised all three services with
  docker-compose + Postgres, and prepared one-click deployment (Vercel + Render blueprint + Neon).
- 3 years of enterprise frontend experience across **React and Angular**, now applied to
  AI product engineering: agent UX, streaming interfaces and evaluation-driven development.

## Licence

MIT — see [LICENSE](LICENSE).
