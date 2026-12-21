"use client";

import { useCallback, useRef, useState } from "react";
import { API_URL, type AgentStep, type ChatResult } from "@/lib/api";

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  text: string;
  result?: ChatResult;
  steps?: AgentStep[];
  error?: string;
}

/**
 * Streams POST /api/chat/stream (SSE over fetch, since EventSource is GET-only).
 * Emits step events first, then answer tokens, then the final payload with
 * citations, tool calls and any pending approval action.
 */
export function useChatStream() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "welcome",
      role: "assistant",
      text: "Hello! I am the AgentDesk demo copilot for Afton Fitness (demo data). Ask about products, prices, stock, delivery or warranty — or ask for a quote or support ticket and I will prepare it for your approval.",
    },
  ]);
  const [busy, setBusy] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  const send = useCallback(async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed || busy) return;
    const userMsg: ChatMessage = { id: crypto.randomUUID(), role: "user", text: trimmed };
    const assistantId = crypto.randomUUID();
    setMessages((prev) => [...prev, userMsg, { id: assistantId, role: "assistant", text: "", steps: [] }]);
    setBusy(true);
    const controller = new AbortController();
    abortRef.current = controller;

    const patch = (fn: (m: ChatMessage) => ChatMessage) =>
      setMessages((prev) => prev.map((m) => (m.id === assistantId ? fn(m) : m)));

    try {
      const res = await fetch(`${API_URL}/api/chat/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: trimmed }),
        signal: controller.signal,
      });
      if (!res.ok || !res.body) throw new Error(`API returned ${res.status}. Is the backend running on port 8000?`);
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";
      for (;;) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() ?? "";
        for (const raw of events) {
          const event = raw.match(/^event: (.+)$/m)?.[1];
          const dataLine = raw.match(/^data: (.+)$/m)?.[1];
          if (!event || !dataLine) continue;
          const data = JSON.parse(dataLine);
          if (event === "step") {
            patch((m) => ({ ...m, steps: [...(m.steps ?? []), data as AgentStep] }));
          } else if (event === "token") {
            patch((m) => ({ ...m, text: m.text + (data.token as string) }));
          } else if (event === "final") {
            const result = data as ChatResult;
            patch((m) => ({ ...m, text: result.answer, result, steps: result.steps }));
          }
        }
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError") {
        patch((m) => ({ ...m, error: err instanceof Error ? err.message : "Something went wrong" }));
      }
    } finally {
      setBusy(false);
      abortRef.current = null;
    }
  }, [busy]);

  const stop = useCallback(() => abortRef.current?.abort(), []);
  const appendAssistant = useCallback((text: string) => {
    setMessages((prev) => [...prev, { id: crypto.randomUUID(), role: "assistant", text }]);
  }, []);

  return { messages, busy, send, stop, appendAssistant };
}
