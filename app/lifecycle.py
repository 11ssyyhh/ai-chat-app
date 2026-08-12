"""M5 case lifecycle: profile, stages, deadlines, milestones, closure and conflict checks."""

import re
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import storage
from app.security import Principal, require_user


router = APIRouter(prefix="/api/cases", tags=["lifecycle"])

LIFECYCLE_STAGES = ("接待", "委托", "立案", "审理", "判决", "执行", "归档")
DEADLINE_TYPES = ("举证期限", "上诉期限", "诉讼时效", "续封期限", "其他")
MILESTONE_TYPES = ("开庭", "调解", "续期", "续费", "结案", "其他")
PARTY_ROLES = ("原告", "被告", "申请人", "被申请人", "第三人", "其他")
CLOSURE_RESULTS = ("胜诉", "败诉", "调解", "撤诉", "执行中", "其他")

STAGE_PATTERN = "^(接待|委托|立案|审理|判决|执行|归档)$"
DEADLINE_PATTERN = "^(举证期限|上诉期限|诉讼时效|续封期限|其他)$"
MILESTONE_PATTERN = "^(开庭|调解|续期|续费|结案|其他)$"
PARTY_PATTERN = "^(原告|被告|申请人|被申请人|第三人|其他)$"
RESULT_PATTERN = "^(胜诉|败诉|调解|撤诉|执行中|其他)$"


class LifecycleUpdate(BaseModel):
    lifecycle_stage: str | None = Field(default=None, pattern=STAGE_PATTERN)
    cause: str | None = Field(default=None, max_length=120)
    amount: str | None = Field(default=None, max_length=40)
    jurisdiction: str | None = Field(default=None, max_length=200)
    assigned_lawyer: str | None = Field(default=None, max_length=80)


class PartyCreate(BaseModel):
    role: str = Field(pattern=PARTY_PATTERN)
    name: str = Field(min_length=1, max_length=200)
    contact: str = Field(default="", max_length=200)
    confirm_conflict: bool = False


class PartyUpdate(BaseModel):
    role: str | None = Field(default=None, pattern=PARTY_PATTERN)
    name: str | None = Field(default=None, min_length=1, max_length=200)
    contact: str | None = Field(default=None, max_length=200)
    confirm_conflict: bool = False


class ConflictCheck(BaseModel):
    role: str = Field(pattern=PARTY_PATTERN)
    name: str = Field(min_length=1, max_length=200)


class DeadlineCreate(BaseModel):
    deadline_type: str = Field(pattern=DEADLINE_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    due_at: str = Field(min_length=1, max_length=40)
    remind_days_before: int = Field(default=7, ge=0, le=90)


class DeadlineUpdate(BaseModel):
    deadline_type: str | None = Field(default=None, pattern=DEADLINE_PATTERN)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_at: str | None = Field(default=None, min_length=1, max_length=40)
    remind_days_before: int | None = Field(default=None, ge=0, le=90)


class MilestoneCreate(BaseModel):
    milestone_type: str = Field(pattern=MILESTONE_PATTERN)
    title: str = Field(min_length=1, max_length=200)
    due_at: str = Field(min_length=1, max_length=40)
    note: str = Field(default="", max_length=500)


class MilestoneUpdate(BaseModel):
    milestone_type: str | None = Field(default=None, pattern=MILESTONE_PATTERN)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_at: str | None = Field(default=None, min_length=1, max_length=40)
    note: str | None = Field(default=None, max_length=500)


class ClosureCreate(BaseModel):
    result: str = Field(pattern=RESULT_PATTERN)
    report: str = Field(default="", max_length=20000)
    archived_checklist: list[str] = Field(default_factory=list)


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


def _normalize_name(name: str) -> str:
    return re.sub(r"\s+", "", name or "").lower()


def _parse_iso(value: str | None):
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _with_countdown(item: dict) -> dict:
    view = dict(item)
    due = _parse_iso(item.get("due_at"))
    if due is None:
        view["days_left"] = None
        view["kind"] = "unknown"
        return view
    now = datetime.now(timezone.utc)
    days_left = (due - now).days
    view["days_left"] = days_left
    if item.get("status") == "done":
        view["kind"] = "done"
    elif days_left < 0:
        view["kind"] = "overdue"
    elif days_left <= 3:
        view["kind"] = "urgent"
    elif days_left <= 7:
        view["kind"] = "upcoming"
    else:
        view["kind"] = "normal"
    return view


def _require_iso(value: str, field: str) -> None:
    if _parse_iso(value) is None:
        raise HTTPException(status_code=422, detail=f"{field} 必须是 ISO 时间格式")


def _build_tasks(deadlines: list[dict], milestones: list[dict]) -> list[dict]:
    tasks = []
    for item in deadlines:
        if item.get("status") != "pending":
            continue
        tasks.append(
            {
                "id": item["id"],
                "source": "deadline",
                "type": item.get("deadline_type"),
                "title": item.get("title"),
                "due_at": item.get("due_at"),
                "days_left": item.get("days_left"),
                "kind": item.get("kind"),
            }
        )
    for item in milestones:
        if item.get("status") != "pending":
            continue
        tasks.append(
            {
                "id": item["id"],
                "source": "milestone",
                "type": item.get("milestone_type"),
                "title": item.get("title"),
                "due_at": item.get("due_at"),
                "days_left": item.get("days_left"),
                "kind": item.get("kind"),
            }
        )
    tasks.sort(key=lambda task: (task.get("days_left") is None, task.get("days_left") or 0))
    return tasks


@router.get("/{case_id}/lifecycle")
def get_lifecycle(case_id: str, principal: Principal = Depends(require_user)):
    case = _ensure_case(case_id, principal)
    parties = storage.list_case_parties(case_id, principal.tenant_id, principal.id)
    deadlines = [
        _with_countdown(item)
        for item in storage.list_case_deadlines(case_id, principal.tenant_id, principal.id)
    ]
    milestones = [
        _with_countdown(item)
        for item in storage.list_case_milestones(case_id, principal.tenant_id, principal.id)
    ]
    closures = storage.list_case_closures(case_id, principal.tenant_id, principal.id)
    current = case.get("lifecycle_stage") or "接待"
    if current not in LIFECYCLE_STAGES:
        current = "接待"
    current_index = LIFECYCLE_STAGES.index(current)
    return {
        "case_id": case_id,
        "profile": {
            "title": case.get("title", ""),
            "cause": case.get("cause", ""),
            "amount": case.get("amount", ""),
            "jurisdiction": case.get("jurisdiction", ""),
            "assigned_lawyer": case.get("assigned_lawyer", ""),
            "skill_id": case.get("skill_id", ""),
        },
        "stages": list(LIFECYCLE_STAGES),
        "current_stage": current,
        "current_index": current_index,
        "parties": parties,
        "deadlines": deadlines,
        "milestones": milestones,
        "closure": closures[0] if closures else None,
        "tasks": _build_tasks(deadlines, milestones),
    }


@router.put("/{case_id}/lifecycle")
def update_lifecycle(
    case_id: str,
    payload: LifecycleUpdate,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if fields.get("lifecycle_stage") == "归档":
        closures = storage.list_case_closures(case_id, principal.tenant_id, principal.id)
        if not closures:
            raise HTTPException(status_code=409, detail="请先创建结案记录再进入归档")
    if not fields:
        return get_lifecycle(case_id, principal)
    changed = [key for key, value in fields.items() if case.get(key) != value]
    storage.update_case(
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
        principal.id,
    )
    storage.add_case_audit(case_id, "lifecycle_updated", principal.id, {"fields": changed})
    return get_lifecycle(case_id, principal)


@router.post("/{case_id}/lifecycle/advance")
def advance_lifecycle(case_id: str, principal: Principal = Depends(require_user)):
    case = _ensure_case(case_id, principal)
    current = case.get("lifecycle_stage") or "接待"
    if current not in LIFECYCLE_STAGES:
        current = "接待"
    index = LIFECYCLE_STAGES.index(current)
    if index >= len(LIFECYCLE_STAGES) - 1:
        raise HTTPException(status_code=409, detail="案件已处于归档阶段")
    target = LIFECYCLE_STAGES[index + 1]
    if target == "归档":
        closures = storage.list_case_closures(case_id, principal.tenant_id, principal.id)
        if not closures:
            raise HTTPException(status_code=409, detail="请先创建结案记录再进入归档")
    storage.update_case(
        case_id,
        {"lifecycle_stage": target},
        principal.tenant_id,
        principal.id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "lifecycle_advanced",
        principal.id,
        {"from": current, "to": target},
    )
    return get_lifecycle(case_id, principal)


@router.get("/{case_id}/parties")
def list_parties(case_id: str, principal: Principal = Depends(require_user)):
    _ensure_case(case_id, principal)
    return {
        "parties": storage.list_case_parties(case_id, principal.tenant_id, principal.id)
    }


@router.post("/{case_id}/parties", status_code=201)
def add_party(
    case_id: str,
    payload: PartyCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    normalized = _normalize_name(payload.name)
    conflicts = storage.find_party_conflicts(
        principal.tenant_id,
        principal.id,
        normalized,
        payload.role,
        exclude_case_id=case_id,
    )
    if conflicts and not payload.confirm_conflict:
        raise HTTPException(
            status_code=409,
            detail={
                "message": "检测到潜在利益冲突，需人工确认后继续",
                "conflicts": conflicts,
            },
        )
    party = storage.create_case_party(
        case_id,
        principal.tenant_id,
        principal.id,
        payload.role,
        payload.name,
        normalized,
        payload.contact,
    )
    storage.add_case_audit(
        case_id,
        "party_added",
        principal.id,
        {"role": payload.role, "name": payload.name, "conflict_confirmed": payload.confirm_conflict},
    )
    return {
        "party": party,
        "conflicts": conflicts,
        "confirmed": payload.confirm_conflict,
    }


@router.put("/{case_id}/parties/{party_id}")
def update_party(
    case_id: str,
    party_id: str,
    payload: PartyUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    existing = storage.get_case_party(party_id, case_id, principal.tenant_id, principal.id)
    if existing is None:
        raise HTTPException(status_code=404, detail="当事人不存在")
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if "name" in fields:
        fields["name_normalized"] = _normalize_name(fields["name"])
        conflicts = storage.find_party_conflicts(
            principal.tenant_id,
            principal.id,
            fields["name_normalized"],
            fields.get("role", existing["role"]),
            exclude_case_id=case_id,
        )
        if conflicts and not payload.confirm_conflict:
            raise HTTPException(
                status_code=409,
                detail={
                    "message": "检测到潜在利益冲突，需人工确认后继续",
                    "conflicts": conflicts,
                },
            )
    updated = storage.update_case_party(
        party_id,
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(case_id, "party_updated", principal.id, {"party_id": party_id})
    return {"party": updated}


@router.delete("/{case_id}/parties/{party_id}", status_code=204)
def delete_party(
    case_id: str,
    party_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    if not storage.delete_case_party(party_id, case_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="当事人不存在")
    storage.add_case_audit(case_id, "party_deleted", principal.id, {"party_id": party_id})
    return None


@router.post("/{case_id}/conflict-check")
def conflict_check(
    case_id: str,
    payload: ConflictCheck,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    conflicts = storage.find_party_conflicts(
        principal.tenant_id,
        principal.id,
        _normalize_name(payload.name),
        payload.role,
        exclude_case_id=case_id,
    )
    return {"conflicts": conflicts}


@router.post("/{case_id}/deadlines", status_code=201)
def add_deadline(
    case_id: str,
    payload: DeadlineCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    _require_iso(payload.due_at, "due_at")
    deadline = storage.create_case_deadline(
        case_id,
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )
    storage.add_case_audit(
        case_id,
        "deadline_added",
        principal.id,
        {"deadline_type": payload.deadline_type, "title": payload.title},
    )
    return _with_countdown(deadline)


@router.put("/{case_id}/deadlines/{deadline_id}")
def update_deadline(
    case_id: str,
    deadline_id: str,
    payload: DeadlineUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    existing = storage.get_case_deadline(deadline_id, case_id, principal.tenant_id, principal.id)
    if existing is None:
        raise HTTPException(status_code=404, detail="期限不存在")
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if "due_at" in fields:
        _require_iso(fields["due_at"], "due_at")
    updated = storage.update_case_deadline(
        deadline_id,
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(case_id, "deadline_updated", principal.id, {"deadline_id": deadline_id})
    return _with_countdown(updated)


@router.post("/{case_id}/deadlines/{deadline_id}/complete")
def complete_deadline(
    case_id: str,
    deadline_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    updated = storage.complete_case_deadline(
        deadline_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="期限不存在")
    storage.add_case_audit(case_id, "deadline_completed", principal.id, {"deadline_id": deadline_id})
    return _with_countdown(updated)


@router.delete("/{case_id}/deadlines/{deadline_id}", status_code=204)
def delete_deadline(
    case_id: str,
    deadline_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    if not storage.delete_case_deadline(deadline_id, case_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="期限不存在")
    storage.add_case_audit(case_id, "deadline_deleted", principal.id, {"deadline_id": deadline_id})
    return None


@router.post("/{case_id}/milestones", status_code=201)
def add_milestone(
    case_id: str,
    payload: MilestoneCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    _require_iso(payload.due_at, "due_at")
    milestone = storage.create_case_milestone(
        case_id,
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )
    storage.add_case_audit(
        case_id,
        "milestone_added",
        principal.id,
        {"milestone_type": payload.milestone_type, "title": payload.title},
    )
    return _with_countdown(milestone)


@router.put("/{case_id}/milestones/{milestone_id}")
def update_milestone(
    case_id: str,
    milestone_id: str,
    payload: MilestoneUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    existing = storage.get_case_milestone(milestone_id, case_id, principal.tenant_id, principal.id)
    if existing is None:
        raise HTTPException(status_code=404, detail="里程碑不存在")
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if "due_at" in fields:
        _require_iso(fields["due_at"], "due_at")
    updated = storage.update_case_milestone(
        milestone_id,
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(case_id, "milestone_updated", principal.id, {"milestone_id": milestone_id})
    return _with_countdown(updated)


@router.post("/{case_id}/milestones/{milestone_id}/complete")
def complete_milestone(
    case_id: str,
    milestone_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    updated = storage.complete_case_milestone(
        milestone_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if updated is None:
        raise HTTPException(status_code=404, detail="里程碑不存在")
    storage.add_case_audit(case_id, "milestone_completed", principal.id, {"milestone_id": milestone_id})
    return _with_countdown(updated)


@router.delete("/{case_id}/milestones/{milestone_id}", status_code=204)
def delete_milestone(
    case_id: str,
    milestone_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    if not storage.delete_case_milestone(milestone_id, case_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="里程碑不存在")
    storage.add_case_audit(case_id, "milestone_deleted", principal.id, {"milestone_id": milestone_id})
    return None


@router.post("/{case_id}/closure", status_code=201)
def close_case(
    case_id: str,
    payload: ClosureCreate,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    existing = storage.list_case_closures(case_id, principal.tenant_id, principal.id)
    if existing:
        raise HTTPException(status_code=409, detail="案件已存在结案记录")
    closure = storage.create_case_closure(
        case_id,
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
        principal.id,
    )
    storage.update_case(
        case_id,
        {
            "lifecycle_stage": "归档",
            "status": "archived",
            "archived_at": storage.now_iso(),
        },
        principal.tenant_id,
        principal.id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "case_closed",
        principal.id,
        {"result": payload.result, "closure_id": closure["id"]},
    )
    return {"closure": closure, "case_id": case_id}


@router.get("/lifecycle-stats")
def lifecycle_stats(principal: Principal = Depends(require_user)):
    by_stage = storage.lifecycle_stage_counts(principal.tenant_id, principal.id)
    by_result = storage.closure_result_counts(principal.tenant_id, principal.id)
    total = sum(by_stage.values())
    return {
        "total": total,
        "by_stage": by_stage,
        "by_result": by_result,
    }
