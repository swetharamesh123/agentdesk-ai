"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { apiFetch, setToken } from "@/lib/api";
import { Card, ErrorNote, PageHeader } from "@/components/ui";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("admin@agentdesk.ai");
  const [password, setPassword] = useState("demo1234");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const res = await apiFetch<{ access_token: string }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ email, password }),
      });
      setToken(res.access_token);
      router.push("/inbox");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed. Is the API running on port 8000?");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <PageHeader title="Demo admin login" subtitle="Seeded account for the portfolio demo. Guest chat does not need login." />
      <Card>
        <form onSubmit={onSubmit} className="space-y-4">
          <div>
            <label htmlFor="email" className="mb-1 block text-sm font-medium text-zinc-300">Email</label>
            <input id="email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
                   className="w-full rounded-lg border border-white/15 bg-zinc-900 px-3 py-2 text-zinc-100 outline-none focus:border-emerald-400" />
          </div>
          <div>
            <label htmlFor="password" className="mb-1 block text-sm font-medium text-zinc-300">Password</label>
            <input id="password" type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
                   className="w-full rounded-lg border border-white/15 bg-zinc-900 px-3 py-2 text-zinc-100 outline-none focus:border-emerald-400" />
          </div>
          {error ? <ErrorNote message={error} /> : null}
          <button type="submit" disabled={busy}
                  className="w-full rounded-lg bg-emerald-400 px-4 py-2.5 font-medium text-zinc-950 transition hover:bg-emerald-300 disabled:opacity-50">
            {busy ? "Signing in…" : "Sign in"}
          </button>
          <p className="text-center text-xs text-zinc-500">JWT auth · PBKDF2 password hashing · token stored in localStorage for the demo</p>
        </form>
      </Card>
    </div>
  );
}
