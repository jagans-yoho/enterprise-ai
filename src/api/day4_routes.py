from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from src.agents.workflow import PENDING_ACTIONS, resolve_approval, run_orchestrator

router = APIRouter(prefix="/agents", tags=["agents-hitl"])


class AgentRunRequest(BaseModel):
    tenant_id: str
    account: str
    user_goal: str
    action_type: str = "READ" 


class ApprovalDecisionRequest(BaseModel):
    action_id: str
    tenant_id: str
    decision: str  


@router.post("/run")
async def run_agent(req: AgentRunRequest):
    return await run_orchestrator(req.tenant_id, req.account, req.user_goal, req.action_type)


@router.get("/approvals")
def list_pending_approvals(tenant_id: str):
    return [a for a in PENDING_ACTIONS.values() if a["tenant_id"] == tenant_id]


@router.post("/approvals")
def approve_or_reject(req: ApprovalDecisionRequest):
    result = resolve_approval(req.action_id, req.tenant_id, req.decision)
    if result.get("status") == "not_found":
        raise HTTPException(status_code=404, detail="Pending action not found for tenant")
    if result.get("status") == "invalid_decision":
        raise HTTPException(status_code=400, detail="Decision must be 'approved' or 'rejected'")
    return result