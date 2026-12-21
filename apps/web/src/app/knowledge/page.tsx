"use client";

import { useCallback, useState } from "react";
import { useInitialLoad } from "@/hooks/useInitialLoad";
import { API_URL, apiFetch, getToken } from "@/lib/api";
import { RequireAuth } from "@/components/Nav";
import { Badge, Card, EmptyState, ErrorNote, PageHeader } from "@/components/ui";

interface DocChunk { id: string; ordinal: number; text: string }
interface Doc { id: string; title: string; source: string; chunk_count: number; chunks: DocChunk[] }

function KnowledgeInner() {
  const [docs, setDocs] = useState<Doc[]>([]);
  const [error, setError] = useState("");
  const [title, setTitle] = useState("");
  const [content, setContent] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");

  const load = useCallback(async () => {
    try {
      const res = await apiFetch<{ documents: Doc[] }>("/api/documents");
      setDocs(res.documents);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load documents");
    }
  }, []);

  useInitialLoad(load);

  async function addDoc(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true); setError(""); setNotice("");
    try {
      const res = await apiFetch<{ chunk_count: number }>("/api/documents", {
        method: "POST", body: JSON.stringify({ title, content }),
      });
      setNotice(`Ingested and chunked into ${res.chunk_count} chunk(s). It is now searchable by the agent.`);
      setTitle(""); setContent("");
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ingest failed");
    } finally { setBusy(false); }
  }

  async function upload(file: File) {
    setBusy(true); setError(""); setNotice("");
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_URL}/api/documents/upload`, {
        method: "POST",
        headers: { Authorization: `Bearer ${getToken()}` },
        body: form,
      });
      if (!res.ok) throw new Error((await res.json().catch(() => ({}))).detail ?? "Upload failed");
      const body = await res.json();
      setNotice(`Uploaded ${file.name}: ${body.chunk_count} chunk(s) indexed.`);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed");
    } finally { setBusy(false); }
  }

  async function remove(id: string) {
    await apiFetch(`/api/documents/${id}`, { method: "DELETE" }).catch(() => undefined);
    await load();
  }

  return (
    <div>
      <PageHeader title="Knowledge base"
                  subtitle="Documents are chunked with overlap and indexed for hybrid BM25 + TF-IDF retrieval. The agent cites these chunks in chat." />
      {error ? <div className="mb-4"><ErrorNote message={error} /></div> : null}
      {notice ? <p className="mb-4 rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-sm text-emerald-200" role="status">{notice}</p> : null}

      <div className="grid gap-6 lg:grid-cols-[380px_1fr]">
        <Card className="h-fit">
          <h2 className="font-semibold text-white">Add a document</h2>
          <form onSubmit={addDoc} className="mt-4 space-y-3">
            <div>
              <label htmlFor="doc-title" className="mb-1 block text-sm text-zinc-400">Title</label>
              <input id="doc-title" required value={title} onChange={(e) => setTitle(e.target.value)}
                     placeholder="e.g. Festival Sale Policy"
                     className="w-full rounded-lg border border-white/15 bg-zinc-900 px-3 py-2 text-zinc-100 outline-none focus:border-emerald-400" />
            </div>
            <div>
              <label htmlFor="doc-content" className="mb-1 block text-sm text-zinc-400">Content</label>
              <textarea id="doc-content" required rows={7} value={content} onChange={(e) => setContent(e.target.value)}
                        placeholder="Paste policy, FAQ or guide text…"
                        className="w-full rounded-lg border border-white/15 bg-zinc-900 px-3 py-2 text-zinc-100 outline-none focus:border-emerald-400" />
            </div>
            <button type="submit" disabled={busy}
                    className="w-full rounded-lg bg-emerald-400 px-4 py-2.5 font-medium text-zinc-950 hover:bg-emerald-300 disabled:opacity-50">
              {busy ? "Ingesting…" : "Ingest document"}
            </button>
          </form>
          <div className="mt-5 border-t border-white/10 pt-4">
            <label htmlFor="doc-upload" className="mb-1 block text-sm text-zinc-400">Or upload .md / .txt / .csv</label>
            <input id="doc-upload" type="file" accept=".md,.txt,.csv"
                   onChange={(e) => { const f = e.target.files?.[0]; if (f) void upload(f); }}
                   className="w-full text-sm text-zinc-400 file:mr-3 file:rounded-lg file:border-0 file:bg-white/10 file:px-3 file:py-1.5 file:text-zinc-100" />
          </div>
        </Card>

        <div className="space-y-4">
          {docs.length === 0 ? <EmptyState title="No documents yet" body="Seed documents appear after the API first starts." /> : null}
          {docs.map((doc) => (
            <Card key={doc.id}>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <h3 className="font-medium text-white">{doc.title}</h3>
                  <p className="mt-1 flex gap-2 text-xs text-zinc-500">
                    <Badge>{doc.source}</Badge><Badge tone="sky">{doc.chunk_count} chunks</Badge>
                  </p>
                </div>
                <button onClick={() => void remove(doc.id)}
                        className="rounded-lg border border-red-500/30 px-3 py-1.5 text-xs text-red-300 hover:bg-red-500/10">
                  Delete
                </button>
              </div>
              <details className="mt-3">
                <summary className="cursor-pointer text-sm text-zinc-400">Preview chunks</summary>
                <div className="mt-2 space-y-2">
                  {doc.chunks.map((c) => (
                    <p key={c.id} className="rounded-lg bg-zinc-900/70 p-3 text-xs leading-relaxed text-zinc-400">
                      <span className="text-zinc-600">#{c.ordinal} · {c.id.slice(0, 8)} · </span>{c.text}
                    </p>
                  ))}
                </div>
              </details>
            </Card>
          ))}
        </div>
      </div>
    </div>
  );
}

export default function KnowledgePage() {
  return <RequireAuth><KnowledgeInner /></RequireAuth>;
}
