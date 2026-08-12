from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app import storage
from app.security import Principal, require_user
from app.skills_admin import skill_enabled_for_tenant


router = APIRouter(prefix="/api/cases", tags=["cases"])

STAGES = ("描述中", "分析中", "证据收集", "文书生成", "已归档")
SKILL_IDS = ("", "labor", "marriage", "rental", "traffic", "debt")
STATUSES = ("active", "archived")


class CaseCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    skill_id: str = Field(default="", max_length=40)
    stage: str = Field(default="描述中", pattern="^(描述中|分析中|证据收集|文书生成|已归档)$")
    summary: dict = {}
    status: str = Field(default="active", pattern="^(active|archived)$")


class CaseUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    skill_id: str | None = Field(default=None, max_length=40)
    stage: str | None = Field(default=None, pattern="^(描述中|分析中|证据收集|文书生成|已归档)$")
    summary: dict | None = None
    status: str | None = Field(default=None, pattern="^(active|archived)$")


def _case_detail(case: dict) -> dict:
    return {
        **case,
        "audits": storage.list_case_audits(case["id"]),
    }


def _ensure_owned(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


@router.post("", status_code=201)
def create_case(payload: CaseCreate, principal: Principal = Depends(require_user)):
    if payload.skill_id not in SKILL_IDS:
        raise HTTPException(status_code=422, detail="案件类型无效")
    if payload.skill_id and not skill_enabled_for_tenant(payload.skill_id, principal.tenant_id):
        raise HTTPException(status_code=422, detail="该技能已停用，无法创建此类案件")
    case = storage.create_case(payload.model_dump(), principal.tenant_id, principal.id)
    storage.add_case_audit(case["id"], "create", principal.id, {"title": case["title"]})
    return _case_detail(case)


@router.get("")
def list_cases(
    status: str | None = None,
    principal: Principal = Depends(require_user),
):
    if status and status not in STATUSES:
        raise HTTPException(status_code=422, detail="状态无效")
    cases = storage.list_cases(principal.tenant_id, principal.id, status)
    return {"cases": cases}


@router.get("/{case_id}")
def get_case(case_id: str, principal: Principal = Depends(require_user)):
    return _case_detail(_ensure_owned(case_id, principal))


@router.put("/{case_id}")
def update_case(
    case_id: str,
    payload: CaseUpdate,
    principal: Principal = Depends(require_user),
):
    existing = _ensure_owned(case_id, principal)
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if "skill_id" in fields and fields["skill_id"] not in SKILL_IDS:
        raise HTTPException(status_code=422, detail="案件类型无效")
    if (
        "skill_id" in fields
        and fields["skill_id"]
        and not skill_enabled_for_tenant(fields["skill_id"], principal.tenant_id)
    ):
        raise HTTPException(status_code=422, detail="该技能已停用，无法用于此案件")
    if "stage" in fields and fields["stage"] not in STAGES:
        raise HTTPException(status_code=422, detail="案件阶段无效")
    if not fields:
        return _case_detail(existing)
    changed = [key for key, value in fields.items() if existing.get(key) != value]
    case = storage.update_case(case_id, fields, principal.tenant_id, principal.id, principal.id)
    storage.add_case_audit(case_id, "update", principal.id, {"fields": changed})
    return _case_detail(case)


@router.post("/{case_id}/archive")
def archive_case(case_id: str, principal: Principal = Depends(require_user)):
    _ensure_owned(case_id, principal)
    storage.update_case(
        case_id,
        {
            "status": "archived",
            "archived_at": storage.now_iso(),
        },
        principal.tenant_id,
        principal.id,
        principal.id,
    )
    storage.add_case_audit(case_id, "archive", principal.id, {})
    return _case_detail(_ensure_owned(case_id, principal))


@router.delete("/{case_id}", status_code=204)
def delete_case(case_id: str, principal: Principal = Depends(require_user)):
    _ensure_owned(case_id, principal)
    storage.add_case_audit(case_id, "delete", principal.id, {})
    storage.delete_case(case_id, principal.tenant_id, principal.id)
    return Response(status_code=204)
