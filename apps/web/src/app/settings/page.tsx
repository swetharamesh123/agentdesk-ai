"use client";

import { useEffect, useState } from "react";
import { API_URL, apiFetch } from "@/lib/api";
import { Badge, Card, ErrorNote, PageHeader } from "@/components/ui";

interface Status {
  provider: string; model: string; demo_mode: boolean; llm_configured: boolean;
  max_agent_steps: number; tenant: string; demo_data_notice: string;
  tools: { read: string[]; write_requires_approval: string[] };
}

export default function SettingsPage() {
  const [status, setStatus] = useState<Status | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<Status>("/api/settings/status").then(setStatus)
      .catch((err) => setError(err instanceof Error ? err.message : "API unreachable"));
  }, []);

  return (
    <div className="mx-auto max-w-3xl">
      <PageHeader title="Settings & provider status"
                  subtitle="The demo runs fully offline in MockLLM mode. Set OPENAI_API_KEY on the API service to switch the same agent loop, tools and guardrails to a real OpenAI-compatible model." />
      {error ? <ErrorNote message={`${error} — is the API running at ${API_URL}?`} /> : null}
      {status ? (
        <div className="space-y-4">
          <Card>
            <h2 className="font-semibold text-white">LLM provider</h2>
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">Mode</dt>
                <dd><Badge tone={status.demo_mode ? "amber" : "emerald"}>{status.demo_mode ? "Demo mode (MockLLM)" : "Live LLM"}</Badge></dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">Provider</dt><dd className="text-zinc-200">{status.provider}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">Model</dt><dd className="text-zinc-200">{status.model}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">API key configured</dt><dd className="text-zinc-200">{status.llm_configured ? "yes" : "no"}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">Max agent steps</dt><dd className="text-zinc-200">{status.max_agent_steps}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">Tenant</dt><dd className="text-zinc-200">{status.tenant}</dd></div>
              <div className="flex justify-between gap-4"><dt className="text-zinc-500">API base URL</dt><dd className="break-all text-zinc-200">{API_URL}</dd></div>
            </dl>
            <p className="mt-4 rounded-lg bg-zinc-900/70 p-3 font-mono text-xs text-zinc-400">
              OPENAI_API_KEY=sk-… OPENAI_MODEL=gpt-4o-mini<br />
              # any OpenAI-compatible endpoint works via OPENAI_BASE_URL
            </p>
          </Card>
          <Card>
            <h2 className="font-semibold text-white">Tool permissions (MCP scopes)</h2>
            <p className="mt-3 text-sm text-zinc-400">Read tools run automatically:</p>
            <div className="mt-2 flex flex-wrap gap-1.5">{status.tools.read.map((t) => <Badge key={t} tone="sky">{t}</Badge>)}</div>
            <p className="mt-4 text-sm text-zinc-400">Write tools require human approval:</p>
            <div className="mt-2 flex flex-wrap gap-1.5">{status.tools.write_requires_approval.map((t) => <Badge key={t} tone="amber">{t}</Badge>)}</div>
            <p className="mt-4 text-xs text-zinc-500">{status.demo_data_notice}</p>
          </Card>
        </div>
      ) : null}
    </div>
  );
}
