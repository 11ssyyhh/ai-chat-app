import re

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field

from app import legal_llm, storage
from app.knowledge.china_laws import TOPICS
from app.security import Principal, require_user
from app.skills import get_manifest


router = APIRouter(prefix="/api/cases", tags=["documents"])

DRAFT_STATUSES = ("draft", "pending_review", "approved", "rejected")

COMMON_TYPO_PAIRS = {
    "证剧": "证据",
    "辨护人": "辩护人",
    "律帅": "律师",
    "和同": "合同",
    "协义": "协议",
    "调结": "调解",
    "起述状": "起诉状",
    "上诉书": "上诉状",
}

KNOWN_LAW_NAMES = sorted(
    {
        law
        for topic in TOPICS
        for law in topic.get("laws", [])
    }
)


class DocumentCreate(BaseModel):
    doc_type: str = Field(min_length=1, max_length=80)
    intake: dict = {}
    summary: dict = {}
    force: bool = False


class DocumentUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, min_length=1, max_length=20000)


class DocumentReview(BaseModel):
    decision: str = Field(pattern="^(approved|rejected)$")
    feedback: str = Field(default="", max_length=2000)


def _proofread(content: str, draft: dict, parties: list[dict]) -> dict:
    issues = []

    for wrong, right in COMMON_TYPO_PAIRS.items():
        if wrong in content:
            issues.append(
                {
                    "type": "typo",
                    "severity": "error",
                    "message": f"疑似错别字「{wrong}」，应为「{right}」",
                }
            )

    placeholders = re.findall(r"_{2,}|待补充|待定|待填|XXX|（此处|\[占位\]", content)
    if placeholders:
        issues.append(
            {
                "type": "placeholder",
                "severity": "warning",
                "message": "正文仍包含占位符或待补充信息",
                "context": "、".join(sorted(set(placeholders))[:5]),
            }
        )

    for left, right in (("（", "）"), ("(", ")"), ("【", "】"), ("[", "]"), ("《", "》")):
        left_count = content.count(left)
        right_count = content.count(right)
        if left_count != right_count:
            issues.append(
                {
                    "type": "punctuation",
                    "severity": "warning",
                    "message": f"括号「{left}」与「{right}」数量不一致（{left_count}/{right_count}）",
                }
            )

    bad_amounts = list(re.finditer(r"(?<!\d)\d{1,3}(?:,\d{4,}|,\d{1,2}(?=\d))", content))
    if bad_amounts:
        issues.append(
            {
                "type": "amount",
                "severity": "error",
                "message": "存在疑似错误的金额分隔格式",
                "context": "、".join(match.group(0) for match in bad_amounts[:5]),
            }
        )

    cited_laws = re.findall(r"《([^》]{1,40})》", content)
    unknown_laws = [
        law
        for law in cited_laws
        if law not in KNOWN_LAW_NAMES
    ]
    if unknown_laws:
        issues.append(
            {
                "type": "citation",
                "severity": "warning",
                "message": "引用了未在白名单中的法规，需人工核对效力状态",
                "context": "、".join(sorted(set(unknown_laws))[:5]),
            }
        )
    if re.search(r"第[0-9零一二三四五六七八九十百千]+条", content) and not draft.get("citations"):
        issues.append(
            {
                "type": "citation",
                "severity": "warning",
                "message": "正文出现法条编号，但草稿引用列表为空，需补充或核对引用",
            }
        )
    if "[未核验]" in content:
        issues.append(
            {
                "type": "citation",
                "severity": "info",
                "message": "正文仍带 [未核验] 标记，定稿前需人工核验",
            }
        )

    role_names = [party.get("name", "") for party in parties if party.get("role") in {"原告", "被告", "申请人", "被申请人"}]
    uses_roles = bool(re.search(r"原告|被告|申请人|被申请人", content))
    if uses_roles and not role_names:
        issues.append(
            {
                "type": "party",
                "severity": "warning",
                "message": "文书使用诉讼角色，但案件未登记原告/被告等当事人信息",
            }
        )
    missing_party_names = [name for name in role_names if name and name not in content]
    if missing_party_names:
        issues.append(
            {
                "type": "party",
                "severity": "info",
                "message": "以下当事人未出现在文书正文，请核对是否使用简称或遗漏",
                "context": "、".join(missing_party_names[:5]),
            }
        )

    counts = {"error": 0, "warning": 0, "info": 0}
    for issue in issues:
        counts[issue["severity"]] = counts.get(issue["severity"], 0) + 1
    return {
        "issues": issues,
        "summary": counts,
        "source": "rules",
        "needs_human_review": True,
        "checked_at": storage.now_iso(),
    }


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


def _ensure_draft(
    document_id: str,
    case_id: str,
    principal: Principal,
) -> dict:
    draft = storage.get_document_draft(
        document_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if draft is None:
        raise HTTPException(status_code=404, detail="文书草稿不存在")
    return draft


def _draft_detail(draft: dict) -> dict:
    return {
        **draft,
        "audits": storage.list_document_audits(draft["id"]),
    }


def _validate_doc_type(case: dict, doc_type: str) -> str:
    manifest = get_manifest(case.get("skill_id", "")) or {}
    doc_types = manifest.get("doc_types", []) or []
    names = {
        (item.get("name") or item.get("id") or ""): item
        for item in doc_types
    }
    match = names.get(doc_type) or names.get(
        next(
            (
                item.get("name")
                for item in doc_types
                if item.get("id") == doc_type
            ),
            "",
        )
    )
    if not match:
        raise HTTPException(status_code=422, detail="该技能下没有对应文书类型")
    return match.get("name") or match.get("id") or doc_type


@router.post("/{case_id}/documents", status_code=201)
def create_document(
    case_id: str,
    payload: DocumentCreate,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    if not case.get("skill_id"):
        raise HTTPException(status_code=422, detail="请先为案件选择技能")
    doc_type = _validate_doc_type(case, payload.doc_type)
    completeness = legal_llm.assess_completeness(
        case["skill_id"],
        payload.intake,
        payload.summary,
    )
    if not completeness["complete"] and not payload.force:
        raise HTTPException(
            status_code=422,
            detail={
                "message": "缺少必填信息",
                "completeness": completeness,
            },
        )

    merged_summary = {
        **(case.get("summary") or {}),
        **payload.summary,
        "intake": {
            **((case.get("summary") or {}).get("intake") or {}),
            **payload.intake,
        },
    }
    answer = legal_llm.generate_document(
        case["skill_id"],
        merged_summary,
        doc_type,
        payload.intake,
    )
    draft = storage.create_document_draft(
        case_id,
        principal.tenant_id,
        principal.id,
        {
            "skill_id": case["skill_id"],
            "doc_type": doc_type,
            "title": f"{case.get('title', '')}-{doc_type}",
            "content": answer.content,
            "status": "pending_review",
            "completeness": completeness,
            "source": answer.source,
            "risk_level": answer.risk_level,
            "citations": answer.citations,
            "unverified_citations": answer.unverified_citations,
            "needs_human_review": True,
        },
    )
    storage.add_document_audit(draft["id"], "generate", principal.id, {"doc_type": doc_type})
    storage.add_case_audit(
        case_id,
        "document_generated",
        principal.id,
        {"document_id": draft["id"], "doc_type": doc_type},
    )
    return _draft_detail(draft)


@router.get("/{case_id}/documents")
def list_documents(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    drafts = storage.list_document_drafts(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    return {"documents": [_draft_detail(draft) for draft in drafts]}


@router.get("/{case_id}/documents/{document_id}")
def get_document(
    case_id: str,
    document_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    return _draft_detail(_ensure_draft(document_id, case_id, principal))


@router.put("/{case_id}/documents/{document_id}")
def update_document(
    case_id: str,
    document_id: str,
    payload: DocumentUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    draft = _ensure_draft(document_id, case_id, principal)
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if not fields:
        return _draft_detail(draft)
    changed = [key for key in fields if draft.get(key) != fields[key]]
    if "content" in changed or "title" in changed:
        fields["status"] = "pending_review"
        fields["reviewed_by"] = None
        fields["reviewed_at"] = None
        fields["feedback"] = ""
    updated = storage.update_document_draft(
        document_id,
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
    )
    storage.add_document_audit(document_id, "edit", principal.id, {"fields": changed})
    storage.add_case_audit(
        case_id,
        "document_edited",
        principal.id,
        {"document_id": document_id, "fields": changed},
    )
    return _draft_detail(updated)


@router.post("/{case_id}/documents/{document_id}/review")
def review_document(
    case_id: str,
    document_id: str,
    payload: DocumentReview,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    draft = _ensure_draft(document_id, case_id, principal)
    if draft.get("status") not in DRAFT_STATUSES:
        raise HTTPException(status_code=409, detail="文书状态不允许审核")
    if payload.decision == "rejected" and not payload.feedback.strip():
        raise HTTPException(status_code=400, detail="驳回时必须填写审核意见")
    updated = storage.update_document_draft(
        document_id,
        case_id,
        {
            "status": payload.decision,
            "reviewed_by": principal.id,
            "reviewed_at": storage.now_iso(),
            "feedback": payload.feedback,
        },
        principal.tenant_id,
        principal.id,
    )
    action = "approved" if payload.decision == "approved" else "rejected"
    storage.add_document_audit(document_id, action, principal.id, {"feedback": payload.feedback})
    storage.add_case_audit(
        case_id,
        f"document_{action}",
        principal.id,
        {"document_id": document_id},
    )
    return _draft_detail(updated)


@router.post("/{case_id}/documents/{document_id}/proofread")
def proofread_document(
    case_id: str,
    document_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    draft = _ensure_draft(document_id, case_id, principal)
    parties = storage.list_case_parties(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    result = _proofread(draft.get("content", ""), draft, parties)
    storage.add_document_audit(
        document_id,
        "proofread",
        principal.id,
        {"summary": result["summary"]},
    )
    storage.add_case_audit(
        case_id,
        "document_proofread",
        principal.id,
        {
            "document_id": document_id,
            "errors": result["summary"].get("error", 0),
            "warnings": result["summary"].get("warning", 0),
        },
    )
    return {"document_id": document_id, **result}


@router.delete("/{case_id}/documents/{document_id}", status_code=204)
def delete_document(
    case_id: str,
    document_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    _ensure_draft(document_id, case_id, principal)
    storage.delete_document_draft(
        document_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "document_deleted",
        principal.id,
        {"document_id": document_id},
    )
    return Response(status_code=204)
