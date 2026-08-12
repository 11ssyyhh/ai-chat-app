from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import storage
from app.security import Principal, get_optional_principal, require_user


router = APIRouter(prefix="/api/skills", tags=["skills"])


class SkillEnabledPayload(BaseModel):
    enabled: bool


def skill_enabled_for_tenant(skill_id: str, tenant_id: str | None) -> bool:
    skill = storage.get_skill(skill_id)
    if skill is None or not skill.get("enabled"):
        return False
    if tenant_id:
        setting = storage.get_tenant_skill_setting(tenant_id, skill_id)
        if setting is not None:
            return bool(setting.get("enabled"))
    return True


def _serialize_skill(skill: dict, tenant_id: str | None) -> dict:
    tenant_setting = (
        storage.get_tenant_skill_setting(tenant_id, skill["id"])
        if tenant_id
        else None
    )
    enabled = (
        bool(tenant_setting["enabled"])
        if tenant_setting is not None
        else bool(skill.get("enabled", True))
    )
    manifest = skill.get("manifest") or {}
    return {
        "id": skill["id"],
        "name": skill.get("name", skill["id"]),
        "version": skill.get("version", ""),
        "source": skill.get("source", "official"),
        "description": skill.get("description", ""),
        "enabled": enabled,
        "tenant_override": tenant_setting is not None,
        "updated_at": skill.get("updated_at", ""),
        "doc_types": manifest.get("doc_types", []),
        "intake_fields": manifest.get("intake_fields", []),
        "manifest": manifest,
    }


@router.get("")
def list_skills(
    principal: Principal | None = Depends(get_optional_principal),
):
    tenant_id = principal.tenant_id if principal and principal.is_user else None
    return {
        "skills": [
            _serialize_skill(skill, tenant_id)
            for skill in storage.list_skills()
        ]
    }


@router.put("/{skill_id}")
def set_skill_enabled(
    skill_id: str,
    payload: SkillEnabledPayload,
    principal: Principal = Depends(require_user),
):
    skill = storage.get_skill(skill_id)
    if skill is None:
        raise HTTPException(status_code=404, detail="技能不存在")
    previous = skill_enabled_for_tenant(skill_id, principal.tenant_id)
    storage.set_tenant_skill_setting(
        principal.tenant_id,
        skill_id,
        payload.enabled,
        principal.id,
    )
    storage.add_skill_audit(
        principal.tenant_id,
        skill_id,
        "enabled" if payload.enabled else "disabled",
        principal.id,
        {"from": previous, "to": payload.enabled},
    )
    return _serialize_skill(storage.get_skill(skill_id), principal.tenant_id)
