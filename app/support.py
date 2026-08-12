from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import storage
from app.security import Principal, require_user


router = APIRouter(prefix="/api", tags=["support"])

TICKET_STATUSES = ("open", "responding", "resolved", "closed")
PRIORITIES = ("normal", "urgent")
TARGET_TYPES = ("document", "case", "chat", "support")


class TicketCreate(BaseModel):
    subject: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2000)
    case_id: str | None = None
    priority: str = Field(default="normal", pattern="^(normal|urgent)$")


class TicketUpdate(BaseModel):
    status: str | None = Field(default=None, pattern="^(open|responding|resolved|closed)$")
    priority: str | None = Field(default=None, pattern="^(normal|urgent)$")
    resolution: str | None = Field(default=None, max_length=4000)
    assigned_to: str | None = Field(default=None, max_length=80)


class FeedbackCreate(BaseModel):
    target_type: str = Field(min_length=1, max_length=30)
    target_id: str | None = Field(default=None, max_length=60)
    case_id: str | None = None
    rating: int = Field(ge=1, le=5)
    category: str = Field(default="", max_length=40)
    comment: str = Field(default="", max_length=2000)


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


def _ensure_ticket(ticket_id: str, principal: Principal) -> dict:
    ticket = storage.get_support_ticket(ticket_id, principal.tenant_id, principal.id)
    if ticket is None:
        raise HTTPException(status_code=404, detail="工单不存在")
    return ticket


@router.post("/support/tickets", status_code=201)
def create_ticket(
    payload: TicketCreate,
    principal: Principal = Depends(require_user),
):
    if payload.case_id:
        _ensure_case(payload.case_id, principal)
    ticket = storage.create_support_ticket(
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )
    if payload.case_id:
        storage.add_case_audit(
            payload.case_id,
            "support_ticket_created",
            principal.id,
            {"ticket_id": ticket["id"]},
        )
    return ticket


@router.get("/support/tickets")
def list_tickets(principal: Principal = Depends(require_user)):
    return {
        "tickets": storage.list_support_tickets(
            principal.tenant_id,
            principal.id,
        )
    }


@router.get("/support/tickets/{ticket_id}")
def get_ticket(
    ticket_id: str,
    principal: Principal = Depends(require_user),
):
    return _ensure_ticket(ticket_id, principal)


@router.put("/support/tickets/{ticket_id}")
def update_ticket(
    ticket_id: str,
    payload: TicketUpdate,
    principal: Principal = Depends(require_user),
):
    ticket = _ensure_ticket(ticket_id, principal)
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if not fields:
        return ticket
    status = fields.get("status")
    if status in {"resolved", "closed"} and not ticket.get("resolved_at"):
        fields["resolved_at"] = storage.now_iso()
    if status and status not in {"resolved", "closed"}:
        fields["resolved_at"] = None
    updated = storage.update_support_ticket(
        ticket_id,
        principal.tenant_id,
        principal.id,
        fields,
    )
    if ticket.get("case_id"):
        storage.add_case_audit(
            ticket["case_id"],
            "support_ticket_updated",
            principal.id,
            {"ticket_id": ticket_id, "fields": list(fields)},
        )
    return updated


@router.post("/feedback", status_code=201)
def create_feedback(
    payload: FeedbackCreate,
    principal: Principal = Depends(require_user),
):
    if payload.target_type not in TARGET_TYPES:
        raise HTTPException(status_code=422, detail="反馈对象类型无效")
    if payload.case_id:
        _ensure_case(payload.case_id, principal)
    return storage.create_feedback(
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )


@router.get("/feedback")
def list_feedback(principal: Principal = Depends(require_user)):
    return {
        "feedback": storage.list_feedback(
            principal.tenant_id,
            principal.id,
        )
    }


@router.get("/audit/report")
def audit_report(principal: Principal = Depends(require_user)):
    tenant_id = principal.tenant_id
    return {
        "tenant_id": tenant_id,
        "scope": "tenant",
        "cases": {
            "total": sum(storage.case_status_counts(tenant_id).values()),
            "by_status": storage.case_status_counts(tenant_id),
        },
        "case_audits": storage.case_audit_action_counts(tenant_id),
        "documents": {
            "by_status": storage.document_status_counts(tenant_id),
        },
        "support": {
            "by_status": storage.support_status_counts(tenant_id),
        },
        "feedback": storage.feedback_summary(tenant_id),
        "feedback_categories": storage.feedback_counts_by_category(tenant_id),
        "skills": storage.skill_audit_counts(tenant_id),
    }
