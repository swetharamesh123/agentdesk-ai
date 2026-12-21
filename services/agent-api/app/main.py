import csv
import io
import json
import logging
import time
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from . import tools as tool_impl
from .agent import run_agent
from .auth import create_token, current_user, verify_password
from .config import settings
from .db import SessionLocal, get_db, init_db
from .evals import run_evals
from .guardrails import redact_pii
from .models import Chunk, Document, EvalRun, Lead, PendingAction, Product, Ticket, Trace, User
from .rag import ingest_document
from .seed import seed_all
from .seed_data import product_dict

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("agentdesk")


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_all(db)
    finally:
        db.close()
    logger.info("AgentDesk API ready provider=%s model=%s", settings.provider, settings.model)
    yield


app = FastAPI(title="AgentDesk AI Support & Sales Copilot API", version="1.0.0",
              description="RAG + MCP tools + evals + observability. Demo tenant: Afton Fitness (demo data).",
              lifespan=lifespan)
app.add_middleware(CORSMiddleware,
                   allow_origins=[o.strip() for o in settings.cors_origins.split(",") if o.strip()],
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.middleware("http")
async def log_requests(request: Request, call_next):
    started = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s in %dms", request.method, request.url.path,
                response.status_code, int((time.perf_counter() - started) * 1000))
    return response


# ---------- schemas ----------
class LoginIn(BaseModel):
    email: str
    password: str


class ChatIn(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class DocumentIn(BaseModel):
    title: str = Field(min_length=1, max_length=512)
    content: str = Field(min_length=1)


class TicketStatusIn(BaseModel):
    status: str


# ---------- public ----------
@app.get("/health")
def health():
    return {"status": "ok", "service": "agentdesk-agent-api",
            "provider": settings.provider, "model": settings.model,
            "demo_mode": settings.provider == "mock"}


@app.get("/api/settings/status")
def settings_status():
    return {"provider": settings.provider, "model": settings.model,
            "demo_mode": settings.provider == "mock",
            "llm_configured": bool(settings.openai_api_key),
            "max_agent_steps": settings.max_agent_steps,
            "tools": {"read": tool_impl.READ_TOOLS, "write_requires_approval": tool_impl.WRITE_TOOLS},
            "tenant": "afton-fitness-demo", "demo_data_notice": "Catalogue prices/stock are demo data."}


@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == body.email.strip().lower()).first()
    if user is None or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"access_token": create_token(user), "token_type": "bearer",
            "user": {"id": user.id, "email": user.email, "name": user.name, "role": user.role}}


@app.get("/api/auth/me")
def me(user: User = Depends(current_user)):
    return {"id": user.id, "email": user.email, "name": user.name, "role": user.role, "tenant": user.tenant}


@app.get("/api/products")
def products(q: str = "", category: str | None = None, db: Session = Depends(get_db)):
    return {"products": tool_impl.search_catalog(db, q, category=category, limit=50),
            "demo_data": True}


@app.post("/api/chat")
def chat(body: ChatIn, db: Session = Depends(get_db)):
    return run_agent(db, body.message)


@app.post("/api/chat/stream")
def chat_stream(body: ChatIn, db: Session = Depends(get_db)):
    """SSE: step events, then answer tokens, then a final payload event."""
    result = run_agent(db, body.message)

    def events():
        for step in result["steps"]:
            yield f"event: step\ndata: {json.dumps(step)}\n\n"
        for token in result["answer"].split(" "):
            yield f"event: token\ndata: {json.dumps({'token': token + ' '})}\n\n"
        yield f"event: final\ndata: {json.dumps(result)}\n\n"

    return StreamingResponse(events(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.post("/api/actions/{action_id}/approve")
def approve_action(action_id: str, db: Session = Depends(get_db)):
    action = db.get(PendingAction, action_id)
    if action is None:
        raise HTTPException(404, "Pending action not found")
    if action.status != "pending":
        raise HTTPException(409, f"Action already {action.status}")
    payload = json.loads(action.payload or "{}")
    if action.action_type == "create_lead":
        result = tool_impl.create_lead(db, payload.get("name", ""), payload.get("contact", ""),
                                       payload.get("interest", ""))
        message = f"Sales lead created (id {result['lead_id']}). The team will contact you with a written quote."
    elif action.action_type == "create_ticket":
        result = tool_impl.create_ticket(db, payload.get("subject", "Support request"),
                                         payload.get("description", ""), payload.get("contact", ""),
                                         payload.get("priority", "normal"))
        message = f"Support ticket created (id {result['ticket_id']}, status {result['status']}). " \
                  f"Ask me for ticket status any time using that id."
    else:
        raise HTTPException(400, "Unknown action type")
    action.status = "executed"
    action.result_id = result.get("lead_id") or result.get("ticket_id") or ""
    db.commit()
    return {"status": "executed", "result": result, "message": message}


@app.post("/api/actions/{action_id}/reject")
def reject_action(action_id: str, db: Session = Depends(get_db)):
    action = db.get(PendingAction, action_id)
    if action is None:
        raise HTTPException(404, "Pending action not found")
    if action.status != "pending":
        raise HTTPException(409, f"Action already {action.status}")
    action.status = "rejected"
    db.commit()
    return {"status": "rejected", "message": "Action discarded. Nothing was submitted."}


# ---------- admin: knowledge base ----------
@app.get("/api/documents")
def list_documents(db: Session = Depends(get_db), user: User = Depends(current_user)):
    docs = db.query(Document).order_by(Document.created_at.desc()).all()
    out = []
    for d in docs:
        chunks = db.query(Chunk).filter(Chunk.document_id == d.id).order_by(Chunk.ordinal).all()
        out.append({"id": d.id, "title": d.title, "source": d.source,
                    "created_at": d.created_at.isoformat() if d.created_at else None,
                    "chunk_count": len(chunks),
                    "chunks": [{"id": c.id, "ordinal": c.ordinal, "text": c.text[:400]} for c in chunks]})
    return {"documents": out}


@app.post("/api/documents")
def create_document(body: DocumentIn, db: Session = Depends(get_db), user: User = Depends(current_user)):
    doc = ingest_document(db, body.title, body.content, source="manual")
    count = db.query(Chunk).filter(Chunk.document_id == doc.id).count()
    return {"id": doc.id, "title": doc.title, "chunk_count": count}


@app.post("/api/documents/upload")
async def upload_document(file: UploadFile = File(...), db: Session = Depends(get_db),
                          user: User = Depends(current_user)):
    name = file.filename or "upload"
    ext = name.rsplit(".", 1)[-1].lower() if "." in name else ""
    if ext not in ("md", "txt", "csv"):
        raise HTTPException(400, "Only .md, .txt and .csv files are supported")
    raw = (await file.read()).decode("utf-8", errors="ignore")
    if ext == "csv":
        rows = list(csv.reader(io.StringIO(raw)))
        content = "\n".join(" | ".join(r) for r in rows)
    else:
        content = raw
    if not content.strip():
        raise HTTPException(400, "File is empty")
    doc = ingest_document(db, name, content, source="upload")
    count = db.query(Chunk).filter(Chunk.document_id == doc.id).count()
    return {"id": doc.id, "title": doc.title, "chunk_count": count}


@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id: str, db: Session = Depends(get_db), user: User = Depends(current_user)):
    doc = db.get(Document, doc_id)
    if doc is None:
        raise HTTPException(404, "Document not found")
    db.delete(doc)
    db.commit()
    return {"status": "deleted", "id": doc_id}


# ---------- admin: inbox ----------
@app.get("/api/leads")
def list_leads(db: Session = Depends(get_db), user: User = Depends(current_user)):
    leads = db.query(Lead).order_by(Lead.created_at.desc()).limit(100).all()
    return {"leads": [{"id": l.id, "name": l.name, "contact": l.contact, "interest": l.interest,
                       "status": l.status,
                       "created_at": l.created_at.isoformat() if l.created_at else None} for l in leads]}


@app.get("/api/tickets")
def list_tickets(db: Session = Depends(get_db), user: User = Depends(current_user)):
    tickets = db.query(Ticket).order_by(Ticket.created_at.desc()).limit(100).all()
    return {"tickets": [{"id": t.id, "subject": t.subject, "description": t.description,
                         "contact": t.contact, "status": t.status, "priority": t.priority,
                         "created_at": t.created_at.isoformat() if t.created_at else None} for t in tickets]}


@app.patch("/api/tickets/{ticket_id}")
def update_ticket(ticket_id: str, body: TicketStatusIn, db: Session = Depends(get_db),
                  user: User = Depends(current_user)):
    if body.status not in ("open", "in_progress", "resolved", "closed"):
        raise HTTPException(400, "Invalid status")
    ticket = db.get(Ticket, ticket_id)
    if ticket is None:
        raise HTTPException(404, "Ticket not found")
    ticket.status = body.status
    db.commit()
    return {"id": ticket.id, "status": ticket.status}


# ---------- admin: observability + evals ----------
@app.get("/api/traces")
def list_traces(limit: int = 50, db: Session = Depends(get_db), user: User = Depends(current_user)):
    traces = db.query(Trace).order_by(Trace.created_at.desc()).limit(min(limit, 200)).all()
    return {"traces": [{
        "id": t.id, "user_message": t.user_message, "answer_preview": t.answer_preview,
        "provider": t.provider, "model": t.model, "steps": json.loads(t.steps or "[]"),
        "tool_calls": json.loads(t.tool_calls or "[]"),
        "guardrail_flags": json.loads(t.guardrail_flags or "[]"),
        "latency_ms": t.latency_ms, "prompt_tokens_est": t.prompt_tokens_est,
        "completion_tokens_est": t.completion_tokens_est, "cost_usd_est": t.cost_usd_est,
        "refused": t.refused,
        "created_at": t.created_at.isoformat() if t.created_at else None,
    } for t in traces]}


@app.get("/api/metrics/summary")
def metrics_summary(db: Session = Depends(get_db), user: User = Depends(current_user)):
    traces = db.query(Trace).all()
    total = len(traces)
    latest_eval = db.query(EvalRun).order_by(EvalRun.created_at.desc()).first()
    return {
        "total_chat_runs": total,
        "refusals": sum(1 for t in traces if t.refused),
        "avg_latency_ms": round(sum(t.latency_ms for t in traces) / total, 1) if total else 0,
        "total_cost_usd_est": round(sum(t.cost_usd_est for t in traces), 6),
        "documents": db.query(Document).count(),
        "chunks": db.query(Chunk).count(),
        "products": db.query(Product).count(),
        "leads": db.query(Lead).count(),
        "tickets": db.query(Ticket).count(),
        "pending_actions": db.query(PendingAction).filter(PendingAction.status == "pending").count(),
        "latest_eval": ({"id": latest_eval.id, "metrics": json.loads(latest_eval.metrics or "{}")}
                        if latest_eval else None),
        "provider": settings.provider, "model": settings.model,
    }


@app.post("/api/evals/run")
def evals_run(db: Session = Depends(get_db), user: User = Depends(current_user)):
    return run_evals(db)


@app.get("/api/evals/latest")
def evals_latest(db: Session = Depends(get_db), user: User = Depends(current_user)):
    run = db.query(EvalRun).order_by(EvalRun.created_at.desc()).first()
    if run is None:
        return {"latest": None}
    return {"latest": {"id": run.id, "metrics": json.loads(run.metrics or "{}"),
                       "results": json.loads(run.results or "[]"), "provider": run.provider,
                       "created_at": run.created_at.isoformat() if run.created_at else None}}


@app.get("/api/evals/runs")
def evals_runs(db: Session = Depends(get_db), user: User = Depends(current_user)):
    runs = db.query(EvalRun).order_by(EvalRun.created_at.desc()).limit(20).all()
    return {"runs": [{"id": r.id, "total_cases": r.total_cases,
                      "metrics": json.loads(r.metrics or "{}"), "provider": r.provider,
                      "created_at": r.created_at.isoformat() if r.created_at else None} for r in runs]}
