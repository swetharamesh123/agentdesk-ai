export const API_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ?? "http://localhost:8000";

const TOKEN_KEY = "agentdesk_token";

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string | null) {
  if (typeof window === "undefined") return;
  if (token) window.localStorage.setItem(TOKEN_KEY, token);
  else window.localStorage.removeItem(TOKEN_KEY);
  window.dispatchEvent(new Event("agentdesk-auth-change"));
}

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getToken();
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      /* keep status text */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export interface AgentStep {
  type: string;
  label: string;
  detail: string;
}

export interface ToolCall {
  name: string;
  args: Record<string, string>;
  result_preview: string;
}

export interface Citation {
  title: string;
  chunk_id: string;
  document_id: string;
  score: number;
}

export interface PendingAction {
  id: string;
  type: "create_lead" | "create_ticket";
  payload: Record<string, string>;
  status: string;
  requires_approval: boolean;
}

export interface ChatResult {
  answer: string;
  citations: Citation[];
  pending_action: PendingAction | null;
  refused: boolean;
  guardrail_flags: string[];
  steps: AgentStep[];
  tool_calls: ToolCall[];
  trace_id: string;
  latency_ms: number;
  provider: string;
  model: string;
  demo_mode: boolean;
}

export interface EvalMetrics {
  total_cases: number;
  pass_rate: number;
  retrieval_recall_at_k: number | null;
  tool_call_accuracy: number | null;
  grounded_answer_rate: number | null;
  refusal_accuracy: number | null;
  avg_latency_ms: number;
  by_category: Record<string, { total: number; passed: number }>;
}

export interface EvalCaseResult {
  id: string;
  category: string;
  query: string;
  passed: boolean;
  expected_tool: string | null;
  tools_used: string[];
  latency_ms: number;
  answer_preview: string;
}

export function pct(v: number | null | undefined): string {
  if (v === null || v === undefined) return "—";
  return `${(v * 100).toFixed(1)}%`;
}
