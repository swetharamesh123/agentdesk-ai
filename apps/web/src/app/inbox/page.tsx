"use client";

import { useCallback, useState } from "react";
import { useInitialLoad } from "@/hooks/useInitialLoad";
import { apiFetch } from "@/lib/api";
import { RequireAuth } from "@/components/Nav";
import { Badge, Card, EmptyState, ErrorNote, PageHeader } from "@/components/ui";

interface Lead { id: string; name: string; contact: string; interest: string; status: string; created_at: string | null }
interface Ticket { id: string; subject: string; description: string; contact: string; status: string; priority: string; created_at: string | null }

const STATUSES = ["open", "in_progress", "resolved", "closed"];

function InboxInner() {
  const [leads, setLeads] = useState<Lead[]>([]);
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const [l, t] = await Promise.all([
        apiFetch<{ leads: Lead[] }>("/api/leads"),
        apiFetch<{ tickets: Ticket[] }>("/api/tickets"),
      ]);
      setLeads(l.leads);
      setTickets(t.tickets);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load inbox");
    }
  }, []);

  useInitialLoad(load);

  async function setStatus(id: string, status: string) {
    await apiFetch(`/api/tickets/${id}`, { method: "PATCH", body: JSON.stringify({ status }) }).catch(() => undefined);
    await load();
  }

  return (
    <div>
      <PageHeader title="Leads & tickets inbox"
                  subtitle="Everything the agent created after human approval lands here. Try it: ask the chat for a quote or a support ticket, approve it, then refresh this page." />
      {error ? <div className="mb-4"><ErrorNote message={error} /></div> : null}
      <div className="grid gap-6 lg:grid-cols-2">
        <section aria-label="Leads">
          <h2 className="mb-3 text-lg font-semibold text-white">Sales leads ({leads.length})</h2>
          <div className="space-y-3">
            {leads.length === 0 ? <EmptyState title="No leads yet" body="Approved create_lead actions will appear here." /> : null}
            {leads.map((lead) => (
              <Card key={lead.id}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-white">{lead.name || "Unnamed lead"}</p>
                  <Badge tone="emerald">{lead.status}</Badge>
                </div>
                <p className="mt-1 text-sm text-zinc-400">{lead.contact}</p>
                <p className="mt-2 text-sm text-zinc-300">{lead.interest}</p>
                <p className="mt-2 text-xs text-zinc-600">id {lead.id}{lead.created_at ? ` · ${new Date(lead.created_at).toLocaleString()}` : ""}</p>
              </Card>
            ))}
          </div>
        </section>

        <section aria-label="Tickets">
          <h2 className="mb-3 text-lg font-semibold text-white">Support tickets ({tickets.length})</h2>
          <div className="space-y-3">
            {tickets.length === 0 ? <EmptyState title="No tickets yet" body="Approved create_ticket actions will appear here." /> : null}
            {tickets.map((ticket) => (
              <Card key={ticket.id}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <p className="font-medium text-white">{ticket.subject}</p>
                  <div className="flex gap-1.5">
                    <Badge tone={ticket.priority === "high" ? "red" : "zinc"}>{ticket.priority}</Badge>
                    <Badge tone="sky">{ticket.status}</Badge>
                  </div>
                </div>
                {ticket.description ? <p className="mt-2 text-sm text-zinc-400">{ticket.description}</p> : null}
                <p className="mt-2 text-xs text-zinc-600">id {ticket.id}{ticket.contact ? ` · ${ticket.contact}` : ""}</p>
                <div className="mt-3 flex items-center gap-2">
                  <label htmlFor={`status-${ticket.id}`} className="text-xs text-zinc-500">Status</label>
                  <select id={`status-${ticket.id}`} value={ticket.status}
                          onChange={(e) => void setStatus(ticket.id, e.target.value)}
                          className="rounded-lg border border-white/15 bg-zinc-900 px-2 py-1.5 text-sm text-zinc-100">
                    {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
                  </select>
                </div>
              </Card>
            ))}
          </div>
        </section>
      </div>
    </div>
  );
}

export default function InboxPage() {
  return <RequireAuth><InboxInner /></RequireAuth>;
}
