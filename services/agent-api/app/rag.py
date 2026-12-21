"""Hybrid retrieval: BM25 + TF-IDF cosine, fused with Reciprocal Rank Fusion.

No external embedding service is required, so the demo runs fully offline.
If OPENAI_API_KEY is set the agent uses a real LLM for generation, while
retrieval stays local and deterministic (documented trade-off in README).
"""
import math
import re
from collections import Counter

from sqlalchemy.orm import Session

from .models import Chunk, Document

STOP = set(
    "the a an and or of to in for on is are do does you your i me my we our it this that with at by from as be can will what how when where which who".split()
)
TOKEN_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if t not in STOP and len(t) > 1]


def chunk_text(text: str, size: int = 700, overlap: int = 120) -> list[str]:
    text = re.sub(r"\n{3,}", "\n\n", text.strip())
    if len(text) <= size:
        return [text] if text else []
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            # prefer a paragraph/sentence break near the end
            window = text[start:end]
            cut = max(window.rfind("\n\n"), window.rfind(". "))
            if cut > size * 0.5:
                end = start + cut + 1
        chunks.append(text[start:end].strip())
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]


def ingest_document(db: Session, title: str, content: str, source: str = "upload",
                    tenant: str = "afton-fitness-demo") -> Document:
    doc = Document(title=title, content=content, source=source, tenant=tenant)
    db.add(doc)
    db.flush()
    for i, piece in enumerate(chunk_text(content)):
        db.add(Chunk(document_id=doc.id, tenant=tenant, ordinal=i, text=piece))
    db.commit()
    db.refresh(doc)
    return doc


def _bm25_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    n = len(docs_tokens)
    if n == 0:
        return []
    avgdl = sum(len(d) for d in docs_tokens) / max(n, 1) or 1
    df: Counter = Counter()
    for d in docs_tokens:
        df.update(set(d))
    scores = []
    k1, b = 1.5, 0.75
    for d in docs_tokens:
        tf = Counter(d)
        score = 0.0
        for t in query_tokens:
            if t not in tf:
                continue
            idf = math.log(1 + (n - df[t] + 0.5) / (df[t] + 0.5))
            denom = tf[t] + k1 * (1 - b + b * len(d) / avgdl)
            score += idf * (tf[t] * (k1 + 1)) / denom
        scores.append(score)
    return scores


def _tfidf_scores(query_tokens: list[str], docs_tokens: list[list[str]]) -> list[float]:
    n = len(docs_tokens)
    if n == 0:
        return []
    df: Counter = Counter()
    for d in docs_tokens:
        df.update(set(d))

    def vec(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        v = {t: (1 + math.log(c)) * math.log(1 + n / (1 + df.get(t, 0))) for t, c in tf.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        return {t: x / norm for t, x in v.items()}

    qv = vec(query_tokens)
    return [sum(qv.get(t, 0.0) * w for t, w in vec(d).items()) for d in docs_tokens]


def search_knowledge(db: Session, query: str, k: int = 4,
                     tenant: str = "afton-fitness-demo") -> list[dict]:
    chunks = db.query(Chunk).filter(Chunk.tenant == tenant).all()
    if not chunks:
        return []
    q_tokens = tokenize(query)
    if not q_tokens:
        return []
    docs_tokens = [tokenize(c.text) for c in chunks]
    bm25 = _bm25_scores(q_tokens, docs_tokens)
    tfidf = _tfidf_scores(q_tokens, docs_tokens)

    def ranks(scores: list[float]) -> dict[int, int]:
        order = sorted(range(len(scores)), key=lambda i: -scores[i])
        return {idx: r + 1 for r, idx in enumerate(order) if scores[idx] > 0}

    r_bm, r_tf = ranks(bm25), ranks(tfidf)
    fused: dict[int, float] = {}
    for idx in set(r_bm) | set(r_tf):
        fused[idx] = (1.0 / (60 + r_bm[idx]) if idx in r_bm else 0) + (
            1.0 / (60 + r_tf[idx]) if idx in r_tf else 0
        )
    # lightweight rerank: title/keyword overlap boost
    titles = {d.id: d.title for d in db.query(Document).filter(Document.tenant == tenant).all()}
    results = []
    for idx, score in fused.items():
        c = chunks[idx]
        title_tokens = set(tokenize(titles.get(c.document_id, "")))
        boost = 0.15 * len(title_tokens & set(q_tokens)) / max(len(q_tokens), 1)
        results.append((score * (1 + boost), c))
    results.sort(key=lambda x: -x[0])
    out = []
    for score, c in results[:k]:
        out.append({
            "chunk_id": c.id,
            "document_id": c.document_id,
            "title": titles.get(c.document_id, "Untitled"),
            "text": c.text,
            "score": round(float(score), 6),
        })
    return out
