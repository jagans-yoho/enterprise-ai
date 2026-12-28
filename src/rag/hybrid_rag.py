from rank_bm25 import BM25Okapi
from pydantic import BaseModel, Field


class RAGAnswer(BaseModel):
    answer: str
    citations: list[str] = Field(default_factory=list)
    confidence: float = Field(ge=0.0, le=1.0)


def filter_by_permission(docs: list[dict], tenant_id: str, role: str) -> list[dict]:
    return [
        d for d in docs
        if d.get("tenant_id") == tenant_id and role in d.get("allowed_roles", [])
    ]


def hybrid_search(
    query: str,
    docs: list[dict],
    tenant_id: str,
    role: str,
    top_k: int = 3,
    vector_scores: dict[int, float] | None = None,
) -> list[dict]:
    scoped = filter_by_permission(docs, tenant_id, role)
    if not scoped:
        return []

    corpus = [d["text"].lower().split() for d in scoped]
    bm25 = BM25Okapi(corpus)
    bm25_scores = bm25.get_scores(query.lower().split())

    max_bm25 = max(bm25_scores) if len(bm25_scores) and max(bm25_scores) > 0 else 1.0
    scored = []
    for idx, doc in enumerate(scoped):
        kw_score = float(bm25_scores[idx]) / max_bm25
        vec_score = (vector_scores or {}).get(idx, 0.5) 
        combined = 0.4 * kw_score + 0.6 * vec_score
        scored.append((combined, doc))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [doc for _, doc in scored[:top_k]]