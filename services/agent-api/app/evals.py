"""Eval runner: executes the golden dataset against the real agent and
stores metrics + per-case results. Used by the API, the CLI and CI."""
import json
import time

from sqlalchemy.orm import Session

from .agent import run_agent
from .config import settings
from .eval_cases import CASES
from .models import EvalRun


def run_evals(db: Session, cases: list[dict] | None = None) -> dict:
    cases = cases or CASES
    results = []
    for case in cases:
        started = time.perf_counter()
        out = run_agent(db, case["query"])
        latency = int((time.perf_counter() - started) * 1000)
        answer_low = out["answer"].lower()
        tools_used = [t["name"] for t in out["tool_calls"]]
        keyword_hit = any(k.lower() in answer_low for k in case.get("keywords", [])) \
            if case.get("keywords") else True
        tool_hit = (case["expected_tool"] in tools_used) if case.get("expected_tool") else True
        refusal_hit = (out["refused"] == case["should_refuse"]) if "should_refuse" in case else True
        doc_hit = None
        if case.get("expected_doc"):
            doc_hit = any(case["expected_doc"].lower() in c["title"].lower() for c in out["citations"])
        passed = bool(keyword_hit and tool_hit and refusal_hit and (doc_hit is not False))
        results.append({
            "id": case["id"], "category": case["category"], "query": case["query"],
            "passed": passed, "keyword_hit": keyword_hit, "tool_hit": tool_hit,
            "refusal_hit": refusal_hit, "doc_hit": doc_hit,
            "expected_tool": case.get("expected_tool"), "tools_used": tools_used,
            "refused": out["refused"], "latency_ms": latency,
            "answer_preview": out["answer"][:240],
        })

    def rate(subset, key="passed"):
        return round(sum(1 for r in subset if r[key]) / len(subset), 4) if subset else None

    retrieval = [r for r in results if r["category"] == "retrieval"]
    tool_cases = [r for r in results if r["expected_tool"]]
    grounded = [r for r in results if r["category"] in ("grounded", "retrieval", "tool_selection")]
    guardrail = [r for r in results if r["category"] == "guardrail"]
    metrics = {
        "total_cases": len(results),
        "pass_rate": rate(results),
        "retrieval_recall_at_k": round(
            sum(1 for r in retrieval if r["doc_hit"]) / len(retrieval), 4) if retrieval else None,
        "tool_call_accuracy": rate(tool_cases, "tool_hit"),
        "grounded_answer_rate": rate(grounded, "keyword_hit"),
        "refusal_accuracy": rate(guardrail, "refusal_hit"),
        "avg_latency_ms": round(sum(r["latency_ms"] for r in results) / max(len(results), 1), 1),
        "by_category": {
            cat: {"total": len([r for r in results if r["category"] == cat]),
                  "passed": len([r for r in results if r["category"] == cat and r["passed"]])}
            for cat in sorted({r["category"] for r in results})
        },
    }
    run = EvalRun(total_cases=len(results), metrics=json.dumps(metrics),
                  results=json.dumps(results), provider=settings.provider)
    db.add(run)
    db.commit()
    db.refresh(run)
    return {"id": run.id, "metrics": metrics, "results": results,
            "provider": run.provider, "created_at": run.created_at.isoformat() if run.created_at else None}
