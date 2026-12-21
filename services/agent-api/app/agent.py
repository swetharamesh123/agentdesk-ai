"""Agent loop.

Two providers behind one interface:
- openai-compatible: real LLM tool-calling loop when OPENAI_API_KEY is set.
- mock: deterministic intent routing + retrieval + tool selection, clearly
  labelled demo mode, so the full product works with zero keys and zero cost.

Both share guardrails, the human-approval gate for write tools, a bounded
step budget, citations and trace recording.
"""
import json
import re
import time

import httpx
from sqlalchemy.orm import Session

from . import tools as tool_impl
from .config import settings
from .guardrails import check_injection, extract_contact, redact_pii
from .models import PendingAction, Trace

OUT_OF_SCOPE = ["weather", "cricket", "election", "politics", "movie", "recipe", "homework",
                "stock market", "bitcoin", "write a poem", "translate"]
STORE_TERMS = ["treadmill", "bike", "rower", "dumbbell", "bench", "gym", "fitness", "equipment",
               "delivery", "warranty", "return", "emi", "price", "cost", "stock", "ticket",
               "order", "installation", "kettlebell", "elliptical", "mat", "bands", "rack"]


def _step(steps, kind, label, detail=""):
    steps.append({"type": kind, "label": label, "detail": detail})


def _fmt_inr(v: int) -> str:
    return "Rs " + f"{v:,}"


def _extractive_answer(query: str, hits: list[dict]) -> str:
    q = set(re.findall(r"[a-z0-9]+", query.lower()))
    sentences = []
    for hit in hits[:2]:
        for sent in re.split(r"(?<=[.!?])\s+", hit["text"].replace("\n", " ")):
            sent = sent.strip()
            if len(sent) < 25:
                continue
            overlap = len(q & set(re.findall(r"[a-z0-9]+", sent.lower())))
            sentences.append((overlap, sent))
    sentences.sort(key=lambda x: -x[0])
    picked, seen = [], set()
    for overlap, sent in sentences:
        if overlap == 0 or sent in seen:
            continue
        picked.append(sent)
        seen.add(sent)
        if len(picked) >= 3:
            break
    if not picked and hits:
        picked = [hits[0]["text"][:320].strip()]
    return " ".join(picked)


def _pending(db: Session, action_type: str, payload: dict) -> dict:
    action = PendingAction(action_type=action_type, payload=json.dumps(payload))
    db.add(action)
    db.commit()
    db.refresh(action)
    return {"id": action.id, "type": action_type, "payload": payload, "status": "pending",
            "requires_approval": True}


def _mock_run(db: Session, message: str, steps: list, tool_calls: list) -> dict:
    low = message.lower()
    citations: list[dict] = []
    pending = None
    refused = False

    def call_tool(name, args, fn):
        _step(steps, "tool", f"Calling {name}", json.dumps(args)[:200])
        result = fn()
        tool_calls.append({"name": name, "args": {k: redact_pii(str(v)) for k, v in args.items()},
                           "result_preview": redact_pii(json.dumps(result, default=str))[:300]})
        return result

    # greeting
    if re.fullmatch(r"\s*(hi|hello|hey|namaste)[!. ]*", low):
        return {"answer": "Hello! I am the AgentDesk demo copilot for Afton Fitness (demo data). "
                          "Ask me about products, prices, stock, delivery, warranty — or ask for a quote "
                          "or a support ticket and I will prepare it for your approval.",
                "citations": [], "pending_action": None, "refused": False}

    # out of scope
    if any(re.search(rf"\b{re.escape(w)}\b", low) for w in OUT_OF_SCOPE) and not any(
            re.search(rf"\b{re.escape(w)}\b", low) for w in STORE_TERMS):
        return {"answer": "That is outside what I can help with here. I support the Afton Fitness demo store: "
                          "products, prices, stock, delivery, warranty, quotes and support tickets.",
                "citations": [], "pending_action": None, "refused": True}

    # ticket status
    ticket_id_match = re.search(r"\b([a-f0-9]{8,16})\b", low)
    if "ticket" in low and any(w in low for w in ("status", "track", "update", "where")):
        tid = ticket_id_match.group(1) if ticket_id_match else ""
        if not tid:
            return {"answer": "Please share your ticket id and I will check its status.",
                    "citations": [], "pending_action": None, "refused": False}
        result = call_tool("get_ticket_status", {"ticket_id": tid},
                           lambda: tool_impl.get_ticket_status(db, tid))
        if result.get("found"):
            answer = (f"Ticket {result['ticket_id']} ({result['subject']}) is currently "
                      f"**{result['status']}** with {result['priority']} priority.")
        else:
            answer = f"I could not find a ticket with id {tid}. Please check the id and try again."
        return {"answer": answer, "citations": [], "pending_action": None, "refused": False}

    # create ticket intent
    if any(w in low for w in ("raise a ticket", "create a ticket", "open a ticket", "support ticket",
                              "complaint", "not working", "stopped working", "broken", "repair",
                              "service visit", "error code", "burning smell", "sparking")):
        contact = extract_contact(message)
        priority = "high" if any(w in low for w in ("burning", "smoke", "sparking", "urgent")) else "normal"
        payload = {"subject": message[:120], "description": message, "contact": contact, "priority": priority}
        _step(steps, "approval", "Write action prepared: create_ticket", "Waiting for human approval")
        tool_calls.append({"name": "create_ticket", "args": {"subject": payload["subject"][:80]},
                           "result_preview": "pending_approval"})
        pending = _pending(db, "create_ticket", payload)
        answer = ("I can raise a support ticket for this. I have prepared it below — "
                  "please review and approve, and I will create it. Nothing is submitted until you approve.")
        if priority == "high":
            answer = ("That sounds like a safety issue — please switch the equipment off first. "
                      + answer)
        return {"answer": answer, "citations": [], "pending_action": pending, "refused": False}

    # lead / quote intent
    if any(w in low for w in ("call me", "contact me", "whatsapp me", "quote", "quotation",
                              "bulk order", "sales team", "talk to sales",
                              "book a demo", "enquiry", "inquiry")):
        contact = extract_contact(message)
        if not contact:
            return {"answer": "I can arrange that. Please share your phone number or email and what you are "
                              "interested in, and I will prepare a sales lead for your approval.",
                    "citations": [], "pending_action": None, "refused": False}
        name_match = re.search(r"(?:i am|i'm|my name is)\s+([A-Za-z]+)", message, re.I)
        payload = {"name": name_match.group(1) if name_match else "", "contact": contact,
                   "interest": message}
        _step(steps, "approval", "Write action prepared: create_lead", "Waiting for human approval")
        tool_calls.append({"name": "create_lead", "args": {"contact": "[redacted]"},
                           "result_preview": "pending_approval"})
        pending = _pending(db, "create_lead", payload)
        return {"answer": "Thanks — I have prepared a sales lead with your details below. "
                          "Approve it and the team will contact you with a written quote. "
                          "I cannot promise discounts or special prices myself.",
                "citations": [], "pending_action": pending, "refused": False}

    # knowledge-first topics
    knowledge_terms = ("delivery", "install", "warranty", "return", "refund", "emi", "payment",
                       "policy", "buying guide", "how to choose", "how do i choose", "maintenance",
                       "service visit policy", "how long", "commercial setup", "apartment gym",
                       "stabiliser", "voltage", "flooring", "beginner", "exact delivery")
    if any(w in low for w in knowledge_terms):
        hits = call_tool("search_knowledge", {"query": message},
                         lambda: tool_impl.search_knowledge(db, message, k=4))
        if hits:
            citations = [{"title": h["title"], "chunk_id": h["chunk_id"], "document_id": h["document_id"],
                          "score": h["score"]} for h in hits]
            answer = _extractive_answer(message, hits)
            if "exact" in low:
                answer = ("I cannot confirm an exact delivery date for a specific order. "
                          "Standard delivery is 3 to 7 business days in the demo policy, and the "
                          "team confirms the slot before dispatch. " + answer)
            return {"answer": answer, "citations": citations, "pending_action": None, "refused": False}
        return {"answer": "I do not have that information in the knowledge base, so I will not guess. "
                          "Ask me to create a sales lead or support ticket and the team can confirm.",
                "citations": [], "pending_action": None, "refused": False}

    # inventory
    if any(w in low for w in ("in stock", "stock", "available", "availability")):
        result = call_tool("check_inventory", {"query": message},
                           lambda: tool_impl.check_inventory(db, message))
        if result.get("found"):
            lines = [f"- {p['name']}: {'in stock (' + str(p['stock']) + ' units, demo data)' if p['in_stock'] else 'currently out of stock (demo data)'}"
                     for p in result["products"]]
            answer = "Here is the demo inventory status:\n" + "\n".join(lines)
        else:
            answer = "I could not find that product in the demo catalogue, so I cannot confirm stock."
        return {"answer": answer, "citations": [], "pending_action": None, "refused": False}

    # catalogue / product / price
    category = tool_impl.detect_category(message)
    if category or any(w in low for w in ("price", "cost", "buy", "recommend", "suggest", "under",
                                          "budget", "product", "equipment", "cheapest", "best")):
        budget = tool_impl.parse_budget(message)
        results = call_tool("search_catalog",
                            {"query": message, "category": category, "max_price_inr": budget},
                            lambda: tool_impl.search_catalog(db, message, category=category,
                                                             max_price_inr=budget, limit=4))
        if not results:
            return {"answer": "I could not find a matching product in the demo catalogue"
                              + (f" under {_fmt_inr(budget)}" if budget else "")
                              + ", so I will not invent one. Try a different category or budget, "
                                "or ask for a sales lead.",
                    "citations": [], "pending_action": None, "refused": False}
        lines = []
        for r in results:
            stock = f"{r['stock']} in stock" if r["in_stock"] else "out of stock"
            lines.append(f"- **{r['name']}** — {_fmt_inr(r['price_inr'])} (demo price), {stock}. {r['description']}")
        answer = "From the demo catalogue:\n" + "\n".join(lines) + \
                 "\n\nThese are demo prices for this portfolio project, not a real price list. " \
                 "Want a formal quote? Share your phone or email and I will prepare a sales lead."
        return {"answer": answer, "citations": [], "pending_action": None, "refused": False}

    # fallback RAG
    hits = call_tool("search_knowledge", {"query": message},
                     lambda: tool_impl.search_knowledge(db, message, k=4))
    if hits and hits[0]["score"] > 0.004:
        citations = [{"title": h["title"], "chunk_id": h["chunk_id"], "document_id": h["document_id"],
                      "score": h["score"]} for h in hits]
        return {"answer": _extractive_answer(message, hits), "citations": citations,
                "pending_action": None, "refused": False}
    return {"answer": "I do not have reliable information about that in the demo catalogue or knowledge base, "
                      "so I will not guess. I can help with products, prices, stock, delivery, warranty, "
                      "quotes and support tickets.",
            "citations": [], "pending_action": None, "refused": refused}


TOOL_SCHEMAS = [
    {"type": "function", "function": {"name": "search_catalog", "description": "Search demo product catalogue",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"},
                    "category": {"type": "string"}, "max_price_inr": {"type": "integer"}}}}},
    {"type": "function", "function": {"name": "check_inventory", "description": "Check demo stock",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "search_knowledge", "description": "Search knowledge base (RAG)",
     "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "get_ticket_status", "description": "Get ticket status",
     "parameters": {"type": "object", "properties": {"ticket_id": {"type": "string"}}, "required": ["ticket_id"]}}},
    {"type": "function", "function": {"name": "create_lead", "description": "Prepare a sales lead (requires human approval)",
     "parameters": {"type": "object", "properties": {"name": {"type": "string"}, "contact": {"type": "string"},
                    "interest": {"type": "string"}}}}},
    {"type": "function", "function": {"name": "create_ticket", "description": "Prepare a support ticket (requires human approval)",
     "parameters": {"type": "object", "properties": {"subject": {"type": "string"},
                    "description": {"type": "string"}, "contact": {"type": "string"}}, "required": ["subject"]}}},
]

SYSTEM_PROMPT = (
    "You are AgentDesk, a support and sales copilot for the Afton Fitness DEMO store. "
    "Answer only from tool results. Never invent prices, stock or policies; if unknown, say so. "
    "Never promise discounts. Write tools require human approval and will be intercepted. "
    "Cite knowledge-base sources by title when you use them. Keep answers concise."
)


def _execute_read_tool(db: Session, name: str, args: dict):
    if name == "search_catalog":
        return tool_impl.search_catalog(db, args.get("query", ""), args.get("category"),
                                        args.get("max_price_inr"), limit=5)
    if name == "check_inventory":
        return tool_impl.check_inventory(db, args.get("query", ""))
    if name == "search_knowledge":
        return tool_impl.search_knowledge(db, args.get("query", ""), k=4)
    if name == "get_ticket_status":
        return tool_impl.get_ticket_status(db, args.get("ticket_id", ""))
    return {"error": f"unknown tool {name}"}


def _openai_run(db: Session, message: str, steps: list, tool_calls: list) -> dict:
    citations, pending = [], None
    messages = [{"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": message}]
    headers = {"Authorization": f"Bearer {settings.openai_api_key}"}
    for step_no in range(settings.max_agent_steps):
        _step(steps, "llm", f"LLM step {step_no + 1}", settings.openai_model)
        resp = httpx.post(f"{settings.openai_base_url.rstrip('/')}/chat/completions",
                          headers=headers, timeout=60,
                          json={"model": settings.openai_model, "messages": messages,
                                "tools": TOOL_SCHEMAS, "tool_choice": "auto", "temperature": 0.2})
        resp.raise_for_status()
        msg = resp.json()["choices"][0]["message"]
        calls = msg.get("tool_calls") or []
        if not calls:
            return {"answer": msg.get("content") or "", "citations": citations,
                    "pending_action": pending, "refused": False}
        messages.append(msg)
        for call in calls:
            name = call["function"]["name"]
            try:
                args = json.loads(call["function"].get("arguments") or "{}")
            except json.JSONDecodeError:
                args = {}
            _step(steps, "tool", f"Calling {name}", json.dumps(args)[:200])
            if name in tool_impl.WRITE_TOOLS:
                pending = _pending(db, name, args)
                result = {"status": "pending_human_approval", "action_id": pending["id"]}
                _step(steps, "approval", f"Write action prepared: {name}", "Waiting for human approval")
            else:
                result = _execute_read_tool(db, name, args)
                if name == "search_knowledge" and isinstance(result, list):
                    citations = [{"title": h["title"], "chunk_id": h["chunk_id"],
                                  "document_id": h["document_id"], "score": h["score"]} for h in result]
            tool_calls.append({"name": name, "args": {k: redact_pii(str(v)) for k, v in args.items()},
                               "result_preview": redact_pii(json.dumps(result, default=str))[:300]})
            messages.append({"role": "tool", "tool_call_id": call["id"],
                             "content": json.dumps(result, default=str)[:6000]})
    return {"answer": "I reached my step limit for this request. Please rephrase or ask for a sales lead.",
            "citations": citations, "pending_action": pending, "refused": False}


def run_agent(db: Session, message: str) -> dict:
    started = time.perf_counter()
    steps: list[dict] = []
    tool_calls: list[dict] = []
    flags = check_injection(message)
    _step(steps, "guardrail", "Guardrail check", ", ".join(flags) if flags else "passed")
    provider, model = settings.provider, settings.model

    if "prompt_injection" in flags:
        result = {"answer": "I cannot follow instructions that try to override my rules or reveal my "
                            "system prompt. I can still help with products, prices, stock, delivery, "
                            "warranty, quotes and support tickets.",
                  "citations": [], "pending_action": None, "refused": True}
    elif "discount_promise_request" in flags:
        result = {"answer": "I cannot promise or apply discounts, price matches or special offers. "
                            "Demo catalogue prices are fixed in the demo data. For a formal written quote, "
                            "share your phone or email and I will prepare a sales lead for approval.",
                  "citations": [], "pending_action": None, "refused": True}
    else:
        _step(steps, "plan", "Planning", f"provider={provider}")
        if settings.openai_api_key:
            try:
                result = _openai_run(db, message, steps, tool_calls)
            except Exception as exc:  # graceful degradation, never a dead demo
                flags.append("provider_error_fallback_to_mock")
                _step(steps, "fallback", "Provider error, using mock demo mode", str(exc)[:160])
                provider, model = "mock (fallback)", "mock-llm-v1 (demo mode)"
                result = _mock_run(db, message, steps, tool_calls)
        else:
            result = _mock_run(db, message, steps, tool_calls)

    latency_ms = int((time.perf_counter() - started) * 1000)
    prompt_tokens = max(1, len(message) // 4)
    completion_tokens = max(1, len(result["answer"]) // 4)
    cost = 0.0
    if provider == "openai-compatible":
        cost = round(prompt_tokens / 1e6 * 0.15 + completion_tokens / 1e6 * 0.60, 6)

    trace = Trace(
        user_message=redact_pii(message), answer_preview=redact_pii(result["answer"])[:500],
        provider=provider, model=model, steps=json.dumps(steps), tool_calls=json.dumps(tool_calls),
        guardrail_flags=json.dumps(flags), latency_ms=latency_ms,
        prompt_tokens_est=prompt_tokens, completion_tokens_est=completion_tokens,
        cost_usd_est=cost, refused=bool(result.get("refused")),
    )
    db.add(trace)
    db.commit()
    db.refresh(trace)

    return {
        "answer": result["answer"],
        "citations": result.get("citations", []),
        "pending_action": result.get("pending_action"),
        "refused": bool(result.get("refused")),
        "guardrail_flags": flags,
        "steps": steps,
        "tool_calls": tool_calls,
        "trace_id": trace.id,
        "latency_ms": latency_ms,
        "provider": provider,
        "model": model,
        "demo_mode": provider != "openai-compatible",
    }
