import hashlib
import json
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession
from src.db.models import DeadLetterEvent, TenantRecord


def compute_hash(payload: dict) -> str:
    canonical = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def upsert_records(session: AsyncSession, tenant_id: str, source: str, records: list[dict]):
    synced = 0
    failed = 0

    for rec in records:
        try:
            ext_id = str(rec["id"])
            c_hash = compute_hash(rec)

            stmt = insert(TenantRecord).values(
                tenant_id=tenant_id,
                source=source,
                external_id=ext_id,
                content_hash=c_hash,
                payload=rec,
            )
            stmt = stmt.on_conflict_do_update(
                constraint="uq_tenant_external",
                set_={"content_hash": c_hash, "payload": rec},
                where=(TenantRecord.content_hash != c_hash),  
            )
            await session.execute(stmt)
            synced += 1
        except Exception as exc:
            session.add(
                DeadLetterEvent(
                    tenant_id=tenant_id,
                    source=source,
                    raw_payload=rec,
                    error_reason=str(exc),
                )
            )
            failed += 1

    await session.commit()
    return {"synced": synced, "failed_to_dlq": failed}