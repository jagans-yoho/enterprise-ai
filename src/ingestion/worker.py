import os
from celery import Celery
from src.ingestion.parser import chunk_text, file_sha256, parse_document

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
celery_app = Celery("ingestion_worker", broker=REDIS_URL, backend=REDIS_URL)

PROCESSED_HASHES: dict[str, str] = {}


@celery_app.task(name="ingest_document")
def ingest_document_task(tenant_id: str, file_path: str, allowed_roles: list[str] | None = None):
    digest = file_sha256(file_path)
    cache_key = f"{tenant_id}:{file_path}"

    if PROCESSED_HASHES.get(cache_key) == digest:
        return {"status": "skipped_unchanged", "tenant_id": tenant_id, "sha256": digest}

    raw_text = parse_document(file_path)
    chunks = chunk_text(raw_text)
    PROCESSED_HASHES[cache_key] = digest

    
    records = [
        {
            "tenant_id": tenant_id,
            "source": file_path,
            "sha256": digest,
            "chunk_index": i,
            "allowed_roles": allowed_roles or ["admin", "agent"],
            "text": ch,
        }
        for i, ch in enumerate(chunks)
    ]
    return {"status": "ingested", "tenant_id": tenant_id, "chunks": len(records), "sha256": digest}