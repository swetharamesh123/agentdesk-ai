"""AgentDesk MCP server.

Exposes the Afton Fitness demo store tools over the Model Context Protocol
so any MCP client (Claude Desktop, Cursor, the AgentDesk agent, tests) can
call them. Read tools run freely; write tools require approved=true, which
the calling application must only set after human approval.

Run:
  python server.py                      # stdio (default, for desktop clients)
  python server.py --transport streamable-http --port 8001

All catalogue data is DEMO DATA for this portfolio project.
"""
import argparse
import json
import os
import re
import uuid
from pathlib import Path

try:  # mcp SDK >= 2.0
    from mcp.server.mcpserver import MCPServer as ServerClass
except ImportError:  # mcp SDK 1.x
    from mcp.server.fastmcp import FastMCP as ServerClass

BASE = Path(__file__).resolve().parent
CATALOG = json.loads((BASE / "data" / "catalog.json").read_text())["products"]
KNOWLEDGE = json.loads((BASE / "data" / "knowledge.json").read_text())["documents"]
STORE_PATH = Path(os.getenv("MCP_STORE_PATH", str(BASE / "mcp_store.json")))

mcp = ServerClass(
    "agentdesk-mcp",
    instructions="Tools for the Afton Fitness demo store (demo data). "
                 "Read tools: search_catalog, check_inventory, search_knowledge, get_ticket_status. "
                 "Write tools create_lead/create_ticket require approved=true after human approval.",
)


def _load_store() -> dict:
    if STORE_PATH.exists():
        try:
            return json.loads(STORE_PATH.read_text())
        except json.JSONDecodeError:
            pass
    return {"leads": [], "tickets": []}


def _save_store(store: dict) -> None:
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STORE_PATH.write_text(json.dumps(store, indent=2))


def _tokens(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


@mcp.tool()
def search_catalog(query: str = "", category: str | None = None,
                   max_price_inr: int | None = None, limit: int = 5) -> dict:
    """[scope: read] Search the demo product catalogue by keyword, category and budget."""
    q = _tokens(query)
    results = []
    for p in CATALOG:
        if category and p["category"] != category:
            continue
        if max_price_inr and p["price_inr"] > max_price_inr:
            continue
        hay = _tokens(f"{p['name']} {p['category']} {p['description']}")
        score = len(q & hay) + (3 if category and p["category"] == category else 0)
        if q and score == 0 and not category:
            continue
        results.append((score, p))
    results.sort(key=lambda x: (-x[0], x[1]["price_inr"]))
    return {"demo_data": True, "products": [
        {**p, "in_stock": p["stock"] > 0} for _, p in results[:limit]]}


@mcp.tool()
def check_inventory(query: str) -> dict:
    """[scope: read] Check demo stock levels for products matching the query."""
    found = search_catalog(query=query, limit=3)["products"]
    if not found:
        return {"found": False, "message": "No matching product in the demo catalogue."}
    return {"found": True, "demo_data": True, "products": [
        {"id": p["id"], "name": p["name"], "stock": p["stock"], "in_stock": p["stock"] > 0}
        for p in found]}


@mcp.tool()
def search_knowledge(query: str, limit: int = 4) -> dict:
    """[scope: read] Search the demo knowledge base (policies, guides, FAQs) for RAG grounding."""
    q = _tokens(query)
    scored = []
    for doc in KNOWLEDGE:
        for i, para in enumerate(re.split(r"\n\s*\n", doc["content"])):
            text = para.strip()
            if not text:
                continue
            score = len(q & _tokens(text)) + 2 * len(q & _tokens(doc["title"]))
            if score:
                scored.append((score, {"title": doc["title"], "chunk_index": i, "text": text}))
    scored.sort(key=lambda x: -x[0])
    return {"demo_data": True, "results": [r for _, r in scored[:limit]]}


@mcp.tool()
def get_ticket_status(ticket_id: str) -> dict:
    """[scope: read] Look up a support ticket created through this MCP server."""
    store = _load_store()
    for t in store["tickets"]:
        if t["id"] == ticket_id or t["id"].startswith(ticket_id):
            return {"found": True, **t}
    return {"found": False, "message": f"No ticket found with id {ticket_id}."}


@mcp.tool()
def create_lead(name: str = "", contact: str = "", interest: str = "",
                approved: bool = False) -> dict:
    """[scope: write] Create a sales lead. Requires approved=true (human approval gate)."""
    if not approved:
        return {"status": "approval_required",
                "message": "Write tools require human approval. Re-call with approved=true only after the user approves."}
    if not contact:
        return {"status": "error", "message": "contact (phone or email) is required"}
    store = _load_store()
    lead = {"id": uuid.uuid4().hex[:16], "name": name, "contact": contact,
            "interest": interest, "status": "new"}
    store["leads"].append(lead)
    _save_store(store)
    return {"status": "created", "lead_id": lead["id"]}


@mcp.tool()
def create_ticket(subject: str, description: str = "", contact: str = "",
                  priority: str = "normal", approved: bool = False) -> dict:
    """[scope: write] Create a support ticket. Requires approved=true (human approval gate)."""
    if not approved:
        return {"status": "approval_required",
                "message": "Write tools require human approval. Re-call with approved=true only after the user approves."}
    store = _load_store()
    ticket = {"id": uuid.uuid4().hex[:16], "subject": subject, "description": description,
              "contact": contact, "priority": priority, "status": "open"}
    store["tickets"].append(ticket)
    _save_store(store)
    return {"status": "created", "ticket_id": ticket["id"], "ticket_status": "open"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--transport", default=os.getenv("MCP_TRANSPORT", "stdio"),
                        choices=["stdio", "streamable-http", "sse"])
    parser.add_argument("--host", default=os.getenv("MCP_HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.getenv("MCP_PORT", "8001")))
    args = parser.parse_args()
    if args.transport == "stdio":
        mcp.run(transport="stdio")
    else:
        mcp.run(transport=args.transport, host=args.host, port=args.port)
