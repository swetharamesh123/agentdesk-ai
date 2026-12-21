"""Tool implementations shared by the agent loop.

The same six tools are exposed externally by services/mcp-server using the
Model Context Protocol. Read tools are safe to run automatically; write
tools (create_lead / create_ticket) only execute after human approval.
"""
import re

from sqlalchemy.orm import Session

from .models import Lead, Product, Ticket
from .rag import search_knowledge as rag_search
from .rag import tokenize
from .seed_data import product_dict

READ_TOOLS = ["search_catalog", "check_inventory", "search_knowledge", "get_ticket_status"]
WRITE_TOOLS = ["create_lead", "create_ticket"]

CATEGORIES = ["treadmill", "bike", "rower", "strength", "elliptical", "accessories", "bundle"]


def search_catalog(db: Session, query: str = "", category: str | None = None,
                   max_price_inr: int | None = None, limit: int = 5) -> list[dict]:
    products = db.query(Product).all()
    q_tokens = set(tokenize(query))
    scored = []
    for p in products:
        if category and p.category != category:
            continue
        if max_price_inr and p.price_inr > max_price_inr:
            continue
        hay = set(tokenize(f"{p.name} {p.category} {p.description}"))
        score = len(q_tokens & hay)
        if category and p.category == category:
            score += 3
        if q_tokens and score == 0 and not category:
            continue
        scored.append((score, -p.price_inr, p))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [product_dict(p) for _, _, p in scored[:limit]]


def check_inventory(db: Session, query: str) -> dict:
    results = search_catalog(db, query, limit=3)
    if not results:
        return {"found": False, "message": "No matching product in the demo catalogue."}
    return {"found": True, "products": [
        {"id": r["id"], "name": r["name"], "stock": r["stock"], "in_stock": r["in_stock"]}
        for r in results]}


def search_knowledge(db: Session, query: str, k: int = 4) -> list[dict]:
    return rag_search(db, query, k=k)


def get_ticket_status(db: Session, ticket_id: str) -> dict:
    t = db.get(Ticket, ticket_id.strip())
    if t is None:
        # allow short prefix lookup for demo convenience
        t = db.query(Ticket).filter(Ticket.id.like(f"{ticket_id.strip()}%")).first()
    if t is None:
        return {"found": False, "message": f"No ticket found with id {ticket_id}."}
    return {"found": True, "ticket_id": t.id, "subject": t.subject, "status": t.status,
            "priority": t.priority, "created_at": t.created_at.isoformat() if t.created_at else None}


def create_lead(db: Session, name: str = "", contact: str = "", interest: str = "") -> dict:
    lead = Lead(name=name, contact=contact, interest=interest)
    db.add(lead)
    db.commit()
    db.refresh(lead)
    return {"lead_id": lead.id, "status": lead.status}


def create_ticket(db: Session, subject: str, description: str = "", contact: str = "",
                  priority: str = "normal") -> dict:
    ticket = Ticket(subject=subject[:512], description=description, contact=contact, priority=priority)
    db.add(ticket)
    db.commit()
    db.refresh(ticket)
    return {"ticket_id": ticket.id, "status": ticket.status}


def parse_budget(text: str) -> int | None:
    m = re.search(r"(?:under|below|within|budget(?: of)?|up to|max)\s*(?:rs\.?|₹|inr)?\s*([\d,]+)\s*(k|thousand|lakh)?", text.lower())
    if not m:
        return None
    value = int(m.group(1).replace(",", ""))
    suffix = m.group(2)
    if suffix in ("k", "thousand"):
        value *= 1000
    elif suffix == "lakh":
        value *= 100000
    return value


def detect_category(text: str) -> str | None:
    low = text.lower()
    mapping = {
        "treadmill": "treadmill", "spin bike": "bike", "exercise bike": "bike", "cycle": "bike",
        "rower": "rower", "rowing": "rower", "dumbbell": "strength", "bench": "strength",
        "kettlebell": "strength", "power rack": "strength", "squat rack": "strength",
        "elliptical": "elliptical", "cross trainer": "elliptical", "yoga mat": "accessories",
        "resistance band": "accessories", "starter kit": "bundle", "home gym kit": "bundle",
    }
    for key, cat in mapping.items():
        if key in low:
            return cat
    return None
