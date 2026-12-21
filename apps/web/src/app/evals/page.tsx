"use client";

import { useCallback, useState } from "react";
import { useInitialLoad } from "@/hooks/useInitialLoad";
import { apiFetch, pct, type EvalCaseResult, type EvalMetrics } from "@/lib/api";
import { RequireAuth } from "@/components/Nav";
import { Badge, Bar, Card, EmptyState, ErrorNote, PageHeader, Stat } from "@/components/ui";

interface Latest { id: string; metrics: EvalMetrics; results: EvalCaseResult[]; provider: string; created_at: string | null }

function EvalsInner() {
  const [latest, setLatest] = useState<Latest | null>(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const [filter, setFilter] = useState("all");

  const load = useCallback(async () => {
    try {
      const res = await apiFetch<{ latest: Latest | null }>("/api/evals/latest");
      setLatest(res.latest);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load evals");
    }
  }, []);

  useInitialLoad(load);

  async function run() {
    setRunning(true); setError("");
    try {
      await apiFetch("/api/evals/run", { method: "POST" });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Eval run failed");
    } finally { setRunning(false); }
  }

  const m = latest?.metrics;
  const results = (latest?.results ?? []).filter((r) => filter === "all" || r.category === filter);
  const categories = ["all", ...Object.keys(m?.by_category ?? {})];

  return (
    <div>
      <PageHeader title="Eval harness"
                  subtitle="48-case golden dataset run against the real agent: retrieval recall@k, tool-call accuracy, grounded answers, refusal accuracy and latency. The same suite gates CI." />
      {error ? <div className="mb-4"><ErrorNote message={error} /></div> : null}
      <div className="mb-6 flex flex-wrap items-center gap-3">
        <button onClick={() => void run()} disabled={running}
                className="rounded-xl bg-emerald-400 px-5 py-2.5 font-medium text-zinc-950 hover:bg-emerald-300 disabled:opacity-50">
          {running ? "Running 48 cases…" : "Run eval suite"}
        </button>
        {latest ? <p className="text-sm text-zinc-500">Latest run {latest.id.slice(0, 8)} · provider {latest.provider}
          {latest.created_at ? ` · ${new Date(latest.created_at).toLocaleString()}` : ""}</p> : null}
      </div>

      {!m ? <EmptyState title="No eval run yet" body="Run the suite to populate scores. It takes a few seconds in mock mode." /> : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <Stat label="Pass rate" value={pct(m.pass_rate)} hint={`${m.total_cases} cases`} />
            <Stat label="Retrieval recall@k" value={pct(m.retrieval_recall_at_k)} hint="expected doc in citations" />
            <Stat label="Tool-call accuracy" value={pct(m.tool_call_accuracy)} hint="expected tool used" />
            <Stat label="Grounded answers" value={pct(m.grounded_answer_rate)} hint="expected facts present" />
            <Stat label="Refusal accuracy" value={pct(m.refusal_accuracy)} hint="guardrail cases" />
            <Stat label="Avg latency" value={`${m.avg_latency_ms} ms`} hint="per case, mock mode" />
          </div>

          <Card className="mt-6">
            <h2 className="font-semibold text-white">By category</h2>
            <div className="mt-4 space-y-3">
              {Object.entries(m.by_category).map(([cat, v]) => (
                <div key={cat} className="grid grid-cols-[140px_1fr_70px] items-center gap-3 text-sm">
                  <span className="capitalize text-zinc-300">{cat.replace("_", " ")}</span>
                  <Bar value={v.total ? v.passed / v.total : 0} />
                  <span className="text-right text-zinc-400">{v.passed}/{v.total}</span>
                </div>
              ))}
            </div>
            <p className="mt-4 text-xs text-zinc-500">
              Honest note: in mock mode the router is deterministic and the golden set was authored alongside it,
              so treat this as a regression gate. With a real LLM key set, the same suite measures the live model.
            </p>
          </Card>

          <div className="mt-6 flex flex-wrap gap-2" aria-label="Filter by category">
            {categories.map((c) => (
              <button key={c} onClick={() => setFilter(c)}
                      className={`rounded-full px-3 py-1.5 text-xs capitalize transition ${filter === c ? "bg-emerald-400 font-medium text-zinc-950" : "border border-white/15 text-zinc-300 hover:bg-white/10"}`}>
                {c.replace("_", " ")}
              </button>
            ))}
          </div>

          <div className="mt-4 overflow-x-auto rounded-2xl border border-white/10">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-white/[0.04] text-xs uppercase tracking-wider text-zinc-500">
                <tr><th className="px-4 py-3">Case</th><th className="px-4 py-3">Query</th><th className="px-4 py-3">Expected tool</th>
                    <th className="px-4 py-3">Tools used</th><th className="px-4 py-3">Latency</th><th className="px-4 py-3">Result</th></tr>
              </thead>
              <tbody>
                {results.map((r) => (
                  <tr key={r.id} className="border-t border-white/5">
                    <td className="px-4 py-2.5 font-mono text-xs text-zinc-400">{r.id}</td>
                    <td className="px-4 py-2.5 text-zinc-200">{r.query}</td>
                    <td className="px-4 py-2.5 text-zinc-400">{r.expected_tool ?? "—"}</td>
                    <td className="px-4 py-2.5 text-zinc-400">{r.tools_used.join(", ") || "—"}</td>
                    <td className="px-4 py-2.5 text-zinc-400">{r.latency_ms} ms</td>
                    <td className="px-4 py-2.5"><Badge tone={r.passed ? "emerald" : "red"}>{r.passed ? "pass" : "fail"}</Badge></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </div>
  );
}

export default function EvalsPage() {
  return <RequireAuth><EvalsInner /></RequireAuth>;
}
