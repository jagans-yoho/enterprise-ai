import shutil
from pathlib import Path
from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel
from src.ingestion.parser import chunk_text, file_sha256, parse_document
from src.rag.hybrid_rag import RAGAnswer, hybrid_search
from src.rag.llm_client import generate_text

router = APIRouter(tags=["ingestion-rag"])

UPLOAD_DIR = Path("sample_docs")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


INDEXED_CHUNKS: list[dict] = []
INGESTED_HASHES: dict[str, str] = {}


class IngestRequest(BaseModel):
    tenant_id: str
    file_path: str
    allowed_roles: list[str] = ["admin", "agent"]


class RAGQueryRequest(BaseModel):
    tenant_id: str
    role: str = "agent"
    query: str


def _index_file(tenant_id: str, file_path: Path, allowed_roles: list[str]) -> dict:
    if not file_path.exists():
        raise HTTPException(status_code=404, detail=f"File not found: {file_path}")

    digest = file_sha256(str(file_path))
    cache_key = f"{tenant_id}:{file_path.name}"

    if INGESTED_HASHES.get(cache_key) == digest:
        return {
            "status": "skipped_unchanged",
            "tenant_id": tenant_id,
            "file": file_path.name,
            "sha256": digest,
        }

    raw_text = parse_document(str(file_path))
    chunks = chunk_text(raw_text)
    if not chunks:
        raise HTTPException(status_code=400, detail="No extractable text found in document.")

    # Remove old chunks for the same file+tenant before re-indexing
    INDEXED_CHUNKS[:] = [
        c for c in INDEXED_CHUNKS
        if not (c["tenant_id"] == tenant_id and c["source"] == file_path.name)
    ]

    for idx, ch in enumerate(chunks):
        INDEXED_CHUNKS.append(
            {
                "tenant_id": tenant_id,
                "allowed_roles": allowed_roles,
                "source": file_path.name,
                "sha256": digest,
                "chunk_index": idx,
                "text": ch,
            }
        )

    INGESTED_HASHES[cache_key] = digest
    return {
        "status": "ingested",
        "tenant_id": tenant_id,
        "file": file_path.name,
        "chunks_indexed": len(chunks),
        "sha256": digest,
    }


@router.post("/documents/upload", status_code=201)
async def upload_and_ingest_document(
    tenant_id: str = Form("tenant_a"),
    allowed_roles: str = Form("admin,agent"),
    file: UploadFile = File(...),
):
    dest = UPLOAD_DIR / file.filename
    with dest.open("wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    roles = [r.strip() for r in allowed_roles.split(",") if r.strip()]
    return _index_file(tenant_id, dest, roles)


@router.post("/documents/ingest", status_code=200)
def ingest_document(req: IngestRequest):
    return _index_file(req.tenant_id, Path(req.file_path), req.allowed_roles)


@router.get("/documents")
def list_indexed_documents(tenant_id: str | None = None):
    docs = {}
    for c in INDEXED_CHUNKS:
        if tenant_id and c["tenant_id"] != tenant_id:
            continue
        key = (c["tenant_id"], c["source"])
        docs[key] = docs.get(key, 0) + 1
    return [
        {"tenant_id": tid, "source": src, "chunks": count}
        for (tid, src), count in docs.items()
    ]


@router.post("/rag/query", response_model=RAGAnswer)
def rag_query(req: RAGQueryRequest):
    hits = hybrid_search(req.query, INDEXED_CHUNKS, req.tenant_id, req.role, top_k=3)
    if not hits:
        return RAGAnswer(
            answer="No authorized documents found.",
            citations=[],
            confidence=0.0,
        )

    context = "\n".join(f"[{h['source']}]: {h['text']}" for h in hits)
    prompt = (
        "Answer the user question strictly using the context below. "
        "If the answer is not in the context, reply 'Not found in authorized documents'.\n\n"
        f"Context:\n{context}\n\nQuestion: {req.query}"
    )
    answer = generate_text(prompt, fallback=" ".join(h["text"] for h in hits))
    citations = list(dict.fromkeys(h["source"] for h in hits))
    return RAGAnswer(
        answer=answer,
        citations=citations,
        confidence=0.90,
    )