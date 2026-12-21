"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { Badge, Card } from "@/components/ui";

interface Status { provider: string; model: string; demo_mode: boolean }

const FEATURES = [
  { title: "MCP tool server", body: "Six real Model Context Protocol tools — catalogue, inventory, knowledge, ticket status, leads, tickets — with read/write permission scopes. Connect it from Claude Desktop or Cursor." },
  { title: "Hybrid RAG with citations", body: "BM25 + TF-IDF retrieval fused with reciprocal-rank fusion and reranking. Answers cite document and chunk ids, and the agent says unknown instead of inventing prices." },
  { title: "Human approval gate", body: "The agent can prepare a sales lead or support ticket, but nothing is submitted until a human approves it in the UI. Bounded agent loop, no runaway tool calls." },
  { title: "Guardrails", body: "Prompt-injection detection, discount-promise refusal, out-of-scope handling and PII redaction in traces — all covered by tests." },
  { title: "Eval harness", body: "48-case golden dataset across retrieval, tool selection, groundedness, guardrails and lead capture, with a CI pass-rate gate and a results dashboard." },
  { title: "Observability", body: "Every chat run stores a trace: steps, tool calls, latency, token and cost estimates, provider/model and guardrail flags." },
];

const STACK = ["Next.js + React + TypeScript", "Tailwind CSS", "FastAPI + Pydantic v2", "SQLAlchemy (SQLite / Postgres)",
  "Model Context Protocol (Python SDK)", "OpenAI-compatible LLM or MockLLM", "Docker + GitHub Actions", "Vercel + Render ready"];

export default function HomePage() {
  const [status, setStatus] = useState<Status | null>(null);
  const [apiDown, setApiDown] = useState(false);

  useEffect(() => {
    apiFetch<Status>("/api/settings/status").then(setStatus).catch(() => setApiDown(true));
  }, []);

  return (
    <div className="space-y-12">
      <section className="pt-6 text-center sm:pt-12">
        <div className="flex flex-wrap items-center justify-center gap-2">
          <Badge tone="emerald">Portfolio project</Badge>
          <Badge>React · TypeScript · FastAPI · MCP</Badge>
          {status ? (
            <Badge tone={status.demo_mode ? "amber" : "sky"}>
              {status.demo_mode ? "Demo mode: MockLLM (no API key needed)" : `Live LLM: ${status.model}`}
            </Badge>
          ) : null}
          {apiDown ? <Badge tone="red">API offline — start the backend to try the live demo</Badge> : null}
        </div>
        <h1 className="mx-auto mt-6 max-w-3xl text-4xl font-semibold tracking-tight text-white sm:text-5xl">
          AgentDesk — an AI support &amp; sales copilot that shows its work
        </h1>
        <p className="mx-auto mt-4 max-w-2xl text-base text-zinc-400 sm:text-lg">
          Not another chatbot wrapper: a tool-calling agent over a real MCP server, grounded in hybrid RAG,
          gated by human approval, measured by an eval harness and traced end to end.
          Demo tenant: <span className="text-zinc-200">Afton Fitness</span>, a gym equipment store (demo data).
        </p>
        <div className="mt-8 flex flex-wrap justify-center gap-3">
          <Link href="/chat" className="rounded-xl bg-emerald-400 px-6 py-3 font-medium text-zinc-950 transition hover:bg-emerald-300">Try the agent chat</Link>
          <Link href="/evals" className="rounded-xl border border-white/15 px-6 py-3 font-medium text-zinc-100 transition hover:bg-white/10">See eval results</Link>
          <Link href="/login" className="rounded-xl border border-white/15 px-6 py-3 font-medium text-zinc-100 transition hover:bg-white/10">Demo admin login</Link>
        </div>
        <p className="mt-3 text-xs text-zinc-500">Guest chat works without login. Admin pages use the seeded demo account shown on the login page.</p>
      </section>

      <section aria-label="Features" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {FEATURES.map((f) => (
          <Card key={f.title}>
            <h2 className="font-semibold text-white">{f.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-zinc-400">{f.body}</p>
          </Card>
        ))}
      </section>

      <section aria-label="Architecture" className="rounded-2xl border border-white/10 bg-white/[0.03] p-6">
        <h2 className="text-lg font-semibold text-white">How a request flows</h2>
        <ol className="mt-4 grid gap-3 text-sm text-zinc-300 sm:grid-cols-2 lg:grid-cols-4">
          {[
            ["1 · Guardrails", "Injection, discount-promise and scope checks run before the model."],
            ["2 · Agent loop", "LLM (or deterministic MockLLM) plans and calls tools, max 6 steps."],
            ["3 · Tools + RAG", "Catalogue, inventory, hybrid retrieval, ticket lookup via MCP contracts."],
            ["4 · Approval + trace", "Writes wait for human approval; every run is traced and evaluable."],
          ].map(([title, body]) => (
            <li key={title} className="rounded-xl bg-zinc-900/70 p-4">
              <p className="font-medium text-emerald-300">{title}</p>
              <p className="mt-1 text-zinc-400">{body}</p>
            </li>
          ))}
        </ol>
        <div className="mt-5 flex flex-wrap gap-2">
          {STACK.map((s) => <Badge key={s}>{s}</Badge>)}
        </div>
      </section>
    </div>
  );
}
