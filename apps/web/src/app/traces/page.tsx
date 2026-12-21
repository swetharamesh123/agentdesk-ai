"use client";

import { useCallback, useState } from "react";
import { useInitialLoad } from "@/hooks/useInitialLoad";
import { apiFetch, pct, type AgentStep, type EvalMetrics, type ToolCall } from "@/lib/api";
import { RequireAuth } from "@/components/Nav";
import { Badge, Card, EmptyState, ErrorNote, PageHeader, Stat } from "@/components/ui";

interface Trace {
  id: string; user_message: string; answer_preview: string; provider: string; model: string;
  steps: AgentStep[]; tool_calls: ToolCall[]; guardrail_flags: string[];
  latency_ms: number; prompt_tokens_est: number; completion_tokens_est: number;
  cost_usd_est: number; refused: boolean; created_at: string | null;
}

interface Summary {
  total_chat_runs: number; refusals: number; avg_latency_ms: number; total_cost_usd_est: number;
  documents: number; chunks: number; products: number; leads: number; tickets: number;
  pending_actions: number; latest_eval: { metrics: EvalMetrics } | null;
}

function TracesInner() {
  const [traces, setTraces] = useState<Trace[]>([]);
  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [t, s] = await Promise.all([
        apiFetch<{ traces: Trace[] }>("/api/traces?limit=50"),
        apiFetch<Summary>("/api/metrics/summary"),
      ]);
      setTraces(t.traces);
      setSummary(s);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load traces");
    }
  }, []);

  useInitialLoad(load);

  return (
    <div>
      <PageHeader title="Traces & observability"
                  subtitle="Every agent run is recorded with PII-redacted input, step timeline, tool calls, latency, token/cost estimates and guardrail flags." />
      {error ? <div className="mb-4"><ErrorNote message={error} /></div> : null}
      {summary ? (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label="Chat runs" value={String(summary.total_chat_runs)} hint={`${summary.refusals} guardrail refusals`} />
          <Stat label="Avg latency" value={`${summary.avg_latency_ms} ms`} hint="end-to-end agent run" />
          <Stat label="Est. LLM cost" value={`$${summary.total_cost_usd_est.toFixed(4)}`} hint="0 in mock demo mode" />
          <Stat label="Latest eval pass" value={pct(summary.latest_eval?.metrics.pass_rate)}
                hint={`${summary.documents} docs · ${summary.chunks} chunks · ${summary.leads} leads · ${summary.tickets} tickets`} />
        </div>
      ) : null}
      <button onClick={() => void load()}
              className="mb-4 rounded-lg border border-white/15 px-4 py-2 text-sm text-zinc-200 hover:bg-white/10">
        Refresh
      </button>
      <div className="space-y-3">
        {traces.length === 0 ? <EmptyState title="No traces yet" body="Send a message in the agent chat and it will be traced here." /> : null}
        {traces.map((t) => (
          <Card key={t.id}>
            <div className="flex flex-wrap items-start justify-between gap-2">
              <p className="max-w-2xl font-medium text-white">{t.user_message}</p>
              <div className="flex flex-wrap gap-1.5">
                <Badge tone={t.provider === "mock" ? "amber" : "sky"}>{t.provider}</Badge>
                <Badge>{t.latency_ms} ms</Badge>
                {t.refused ? <Badge tone="red">refused</Badge> : null}
                {t.guardrail_flags.map((f) => <Badge key={f} tone="red">{f}</Badge>)}
              </div>
            </div>
            <p className="mt-2 line-clamp-2 text-sm text-zinc-400">{t.answer_preview}</p>
            <p className="mt-2 text-xs text-zinc-600">
              trace {t.id} · model {t.model} · ~{t.prompt_tokens_est + t.completion_tokens_est} tokens · est ${t.cost_usd_est.toFixed(6)}
              {t.created_at ? ` · ${new Date(t.created_at).toLocaleString()}` : ""}
            </p>
            <details className="mt-3">
              <summary className="cursor-pointer text-sm text-zinc-400">
                Steps ({t.steps.length}) · tools ({t.tool_calls.map((c) => c.name).join(", ") || "none"})
              </summary>
              <ol className="mt-2 space-y-1.5 rounded-lg bg-zinc-900/70 p-3">
                {t.steps.map((s, i) => (
                  <li key={i} className="flex flex-wrap items-baseline gap-2 text-xs">
                    <Badge tone={s.type === "tool" ? "sky" : s.type === "approval" ? "amber" : "zinc"}>{s.type}</Badge>
                    <span className="text-zinc-300">{s.label}</span>
                    {s.detail ? <span className="break-all text-zinc-500">{s.detail}</span> : null}
                  </li>
                ))}
              </ol>
            </details>
          </Card>
        ))}
      </div>
    </div>
  );
}

export default function TracesPage() {
  return <RequireAuth><TracesInner /></RequireAuth>;
}
