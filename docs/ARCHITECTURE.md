# AgentDesk architecture

## Goal

Show what a production AI feature actually needs beyond a chat box: tools with permissions,
grounded retrieval, human approval for side effects, guardrails, evaluation and observability —
in a codebase a reviewer can run in two commands with zero API keys.

## Components

| Component | Responsibility |
|---|---|
| `apps/web` | Next.js/React/TypeScript console. Guest chat + JWT admin (knowledge, inbox, evals, traces, settings). Streaming via SSE-over-fetch in `useChatStream`. |
| `services/agent-api` | FastAPI service: auth, guardrails, agent loop, hybrid RAG, approval gate, eval runner, traces/metrics, seed data. SQLite default, Postgres via `DATABASE_URL`. |
| `services/mcp-server` | Standalone MCP server (official Python SDK) exposing the same six tool contracts over stdio and streamable HTTP, with its own demo data and JSON store. Usable from Claude Desktop/Cursor without the web app. |

The agent-api executes tools in-process against its database for latency and transactional
consistency, using exactly the MCP tool contracts (names, arguments, read/write scopes).
External MCP clients get the same tools from the MCP server. This mirrors a common production
pattern: internal tool registry for the first-party agent, MCP gateway for third-party clients.

## Request lifecycle (chat)

1. **Guardrails first** — injection patterns, discount-promise requests. Refusals never reach the model.
2. **Plan** — provider abstraction: OpenAI-compatible tool-calling loop (max 6 steps) when
   `OPENAI_API_KEY` is set; deterministic MockLLM router otherwise. Provider errors fall back
   to mock with a trace flag instead of failing the demo.
3. **Tools** — read tools execute immediately; write tools (`create_lead`, `create_ticket`)
   create a `PendingAction` and stop. The UI renders an approval card; approve executes,
   reject discards, double-approve returns 409.
4. **Grounding** — catalogue answers only from product rows; policy answers only from retrieved
   chunks with citations; no match means "unknown", never an invented price.
5. **Trace** — steps, tool calls, latency, token/cost estimates, guardrail flags and a
   PII-redacted copy of the input are persisted for the traces page and metrics.

## Retrieval

Chunking (700 chars, 120 overlap, paragraph/sentence-aware) → BM25 and TF-IDF cosine over all
chunks → reciprocal-rank fusion → title-overlap rerank boost. Deliberately dependency-light and
fully offline; the interface (`search_knowledge(query, k) -> [{chunk_id, title, text, score}]`)
is where neural embeddings/pgvector would slot in without touching the agent.

## Evals

48 golden cases run through the real `run_agent` path (not mocks of it). Scoring: expected tool
present, expected document cited, expected facts present, refusal correctness. Stored per run
with per-case results; CLI gate `--min-pass-rate 0.85` in CI. Mock-mode scores are a regression
gate (deterministic router, co-authored dataset) — stated plainly in the README and dashboard.

## Data model

`users`, `documents`, `chunks`, `products`, `leads`, `tickets`, `pending_actions`, `traces`,
`eval_runs` — all tenant-scoped (`afton-fitness-demo` seed) so multi-tenancy is a filter, not a
rewrite. Seed data is labelled demo everywhere it surfaces.

## Security posture

JWT + PBKDF2, CORS allowlist, non-root containers, secrets only via env, PII redaction in
traces, approval gate on side effects. Known demo trade-offs (localStorage token, approval id
as capability, no rate limiting) are listed in the README with the hardening path.

## Failure modes handled

- No LLM key → MockLLM demo mode, labelled in UI/API.
- LLM provider error → automatic mock fallback with trace flag.
- Unknown product/policy → explicit unknown, offer lead/ticket.
- Write without approval → pending action only; MCP write without `approved=true` → refused.
- Double approval → 409. Bad upload type → 400. Admin endpoint without JWT → 401.
