import asyncio
import uuid
from datetime import datetime, timezone
from src.rag.llm_client import generate_text
from src.agents.guards import (
    check_hourly_rate_limit,
    detect_prompt_injection,
    mask_pii,
    wrap_untrusted_context,
)


PENDING_ACTIONS: dict[str, dict] = {}
AUDIT_LOGS: list[dict] = []


async def research_account_tool(account: str) -> dict:
    await asyncio.sleep(0.05)  
    return {"account": account, "summary": f"Enterprise account {account} active."}


async def fetch_tickets_tool(account: str) -> dict:
    await asyncio.sleep(0.05)
    return {"account": account, "open_tickets": 2, "sla_risk": "low"}


def log_audit(tenant_id: str, action: str, status: str, detail: str):
    AUDIT_LOGS.append(
        {
            "tenant_id": tenant_id,
            "action": action,
            "status": status,
            "detail": mask_pii(detail),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
    )


async def run_orchestrator(
    tenant_id: str, account: str, user_goal: str, action_type: str = "READ"
) -> dict:
    if not check_hourly_rate_limit(tenant_id):
        log_audit(tenant_id, "agent_run", "blocked", "Hourly rate limit exceeded")
        return {"status": "rate_limited", "message": "Hourly rate limit exceeded."}

    if detect_prompt_injection(user_goal):
        log_audit(
            tenant_id,
            "agent_run",
            "blocked",
            f"Prompt injection detected: {user_goal}",
        )
        return {"status": "blocked", "reason": "Potential prompt injection detected."}

    results = await asyncio.gather(
        research_account_tool(account),
        fetch_tickets_tool(account),
        return_exceptions=True,
    )

    research_out = (
        results[0]
        if not isinstance(results[0], Exception)
        else {"error": str(results[0])}
    )
    tickets_out = (
        results[1]
        if not isinstance(results[1], Exception)
        else {"error": str(results[1])}
    )

    safe_context = wrap_untrusted_context(f"{research_out} | {tickets_out}")
    prompt = (
        f"You are an enterprise operations assistant. "
        f"Draft a concise, professional follow-up message for account '{account}'.\n"
        f"Goal: {mask_pii(user_goal)}\n"
        f"Context: {safe_context}"
    )
    draft = generate_text(
        prompt,
        fallback=f"Draft outreach for {account}: Follow up on open tickets.",
    )

    if action_type.upper() in ("WRITE", "SEND"):
        action_id = str(uuid.uuid4())
        PENDING_ACTIONS[action_id] = {
            "action_id": action_id,
            "tenant_id": tenant_id,
            "action_type": action_type.upper(),
            "account": account,
            "draft": mask_pii(draft),
            "status": "pending",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        log_audit(
            tenant_id,
            action_type.upper(),
            "pending_approval",
            f"Queued action {action_id}",
        )
        return {
            "status": "pending_approval",
            "action_id": action_id,
            "draft": mask_pii(draft),
            "context_preview": safe_context,
        }

    log_audit(tenant_id, "READ", "completed", f"Researched {account}")
    return {
        "status": "completed",
        "draft": mask_pii(draft),
        "research": research_out,
        "tickets": tickets_out,
    }


def resolve_approval(action_id: str, tenant_id: str, decision: str) -> dict:
    item = PENDING_ACTIONS.get(action_id)
    if not item or item["tenant_id"] != tenant_id:
        return {"status": "not_found"}

    if decision not in ("approved", "rejected"):
        return {"status": "invalid_decision"}

    item["status"] = decision
    log_audit(
        tenant_id,
        item["action_type"],
        decision,
        f"Action {action_id} {decision} by reviewer",
    )
    return item