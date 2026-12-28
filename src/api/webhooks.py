import hashlib
import hmac
from fastapi import APIRouter, BackgroundTasks, Header, HTTPException, Request
from config.settings import settings

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


def verify_hmac_signature(raw_body: bytes, signature: str | None) -> bool:
    if not signature:
        return False
    expected = hmac.new(
        settings.WEBHOOK_HMAC_SECRET.encode("utf-8"),
        raw_body,
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, signature)


async def process_webhook_event(tenant_id: str, payload: dict):
    print(f"[webhook] Processed event for tenant={tenant_id}: {payload.get('event_type')}")


@router.post("/events", status_code=202)
async def receive_webhook(
    request: Request,
    background_tasks: BackgroundTasks,
    x_signature_256: str | None = Header(default=None),
    x_tenant_id: str = Header(default="tenant_a"),
):
    raw_body = await request.body()
    if not verify_hmac_signature(raw_body, x_signature_256):
        raise HTTPException(status_code=401, detail="Invalid HMAC-SHA256 signature")

    payload = await request.json()
    background_tasks.add_task(process_webhook_event, x_tenant_id, payload)
    return {"status": "accepted", "tenant_id": x_tenant_id}