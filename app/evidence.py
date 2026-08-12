import base64
import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile
from pydantic import BaseModel, Field

from app import multimodal, storage
from app.security import Principal, require_user


router = APIRouter(prefix="/api/cases", tags=["evidence"])

ALLOWED_EXTENSIONS = {
    ".pdf",
    ".jpg",
    ".jpeg",
    ".png",
    ".doc",
    ".docx",
    ".xls",
    ".xlsx",
    ".mp3",
    ".wav",
    ".webm",
    ".mp4",
}
MAX_UPLOAD_BYTES = 20 * 1024 * 1024
UPLOAD_ROOT = Path(
    os.environ.get("MY_LEGAL_UPLOAD_DIR")
    or (Path(__file__).resolve().parent.parent / "data" / "uploads")
)

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac", ".webm"}

_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
}


def _mime(extension: str) -> str:
    return _MIME.get(extension, "application/octet-stream")


def _replace_ai_blocks(note: str, block: str) -> str:
    keep: list[str] = []
    in_ai = False
    for line in (note or "").splitlines():
        if line.startswith("【AI "):
            in_ai = True
            continue
        if line.startswith("【") and in_ai:
            in_ai = False
        if not in_ai:
            keep.append(line)
    base = "\n".join(line for line in keep if line.strip()).strip()
    return (base + "\n\n" + block).strip() if base else block


def _vision_note_block(result: dict) -> str:
    lines = ["【AI 视觉分析】"]
    if result.get("summary"):
        lines.append(f"- 概述：{result['summary']}")
    if result.get("ocr"):
        lines.append(f"- OCR 文本：{result['ocr']}")
    objects = result.get("objects") or []
    if objects:
        lines.append(f"- 识别对象：{'、'.join(str(item) for item in objects)}")
    if result.get("risk"):
        lines.append(f"- 风险：{result['risk']}")
    return "\n".join(lines)


def _audio_note_block(result: dict) -> str:
    return "【AI 语音转写】\n- 转写文本：" + str(result.get("text", ""))


def _analyze_file_content(extension: str, content: bytes, filename: str) -> str | None:
    if extension in IMAGE_EXTENSIONS:
        mime = _mime(extension)
        data_url = (
            f"data:{mime};base64,"
            + base64.b64encode(content).decode("ascii")
        )
        return _vision_note_block(
            multimodal.analyze_image(data_url, filename, mime)
        )
    if extension in AUDIO_EXTENSIONS:
        return _audio_note_block(
            multimodal.transcribe_audio(content, filename, _mime(extension))
        )
    return None

EVIDENCE_CATEGORY_GUIDE = {
    "labor": [
        {"category": "合同文件", "purpose": "证明劳动关系与合同约定"},
        {"category": "工资流水", "purpose": "证明工资标准与欠薪金额"},
        {"category": "考勤记录", "purpose": "证明出勤与加班事实"},
        {"category": "沟通记录", "purpose": "证明工作沟通与催告过程"},
        {"category": "社保记录", "purpose": "证明社保缴纳情况"},
    ],
    "marriage": [
        {"category": "身份关系", "purpose": "证明婚姻与家庭成员关系"},
        {"category": "财产凭证", "purpose": "证明共同财产范围"},
        {"category": "债务凭证", "purpose": "证明共同债务情况"},
        {"category": "抚养记录", "purpose": "证明抚养事实与能力"},
    ],
    "rental": [
        {"category": "租赁合同", "purpose": "证明租赁关系与约定"},
        {"category": "付款凭证", "purpose": "证明租金与押金支付"},
        {"category": "交接记录", "purpose": "证明房屋交付与验收"},
        {"category": "沟通记录", "purpose": "证明协商与催告过程"},
    ],
    "traffic": [
        {"category": "事故认定", "purpose": "证明责任划分"},
        {"category": "医疗票据", "purpose": "证明医疗费用与伤情"},
        {"category": "维修发票", "purpose": "证明车辆损失"},
        {"category": "误工证明", "purpose": "证明误工损失"},
    ],
    "debt": [
        {"category": "借据合同", "purpose": "证明借贷合意"},
        {"category": "转账记录", "purpose": "证明款项交付"},
        {"category": "沟通记录", "purpose": "证明催收与还款协商"},
    ],
}


class EvidenceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=80)
    required: bool = False
    note: str = ""


class EvidenceUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, min_length=1, max_length=80)
    required: bool | None = None
    note: str | None = None


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="case not found")
    return case


def _ensure_evidence(
    evidence_id: str,
    case_id: str,
    principal: Principal,
) -> dict:
    item = storage.get_evidence_item(
        evidence_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if item is None:
        raise HTTPException(status_code=404, detail="evidence not found")
    return item


def _safe_segment(value: str | None) -> str:
    segment = Path(value or "").name
    if not segment or segment in {".", ".."}:
        raise HTTPException(status_code=400, detail="invalid path segment")
    return segment


def _upload_disk_path(relative_path: str) -> Path:
    relative_path = relative_path.replace("\\", "/")
    if relative_path.startswith("data/uploads/"):
        relative_path = relative_path[len("data/uploads/"):]
    candidate = (UPLOAD_ROOT / relative_path).resolve()
    root = UPLOAD_ROOT.resolve()
    if candidate != root and root not in candidate.parents:
        raise HTTPException(status_code=400, detail="invalid file path")
    return candidate


def _delete_upload_file(relative_path: str | None) -> None:
    if not relative_path:
        return
    try:
        _upload_disk_path(relative_path).unlink(missing_ok=True)
    except OSError:
        pass


@router.post("/{case_id}/evidence", status_code=201)
def create_evidence(
    case_id: str,
    payload: EvidenceCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    return storage.create_evidence_item(
        case_id,
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )


@router.get("/{case_id}/evidence")
def list_evidence(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    items = storage.list_evidence_items(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    return {"evidence": items}


@router.put("/{case_id}/evidence/{evidence_id}")
def update_evidence(
    case_id: str,
    evidence_id: str,
    payload: EvidenceUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    existing = _ensure_evidence(evidence_id, case_id, principal)
    fields = {
        key: value
        for key, value in payload.model_dump().items()
        if value is not None
    }
    if not fields:
        return existing
    return storage.update_evidence_item(
        evidence_id,
        case_id,
        fields,
        principal.tenant_id,
        principal.id,
    )


@router.delete("/{case_id}/evidence/{evidence_id}", status_code=204)
def delete_evidence(
    case_id: str,
    evidence_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    item = _ensure_evidence(evidence_id, case_id, principal)
    storage.delete_evidence_item(
        evidence_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    _delete_upload_file(item.get("file_path"))
    return Response(status_code=204)


@router.post("/{case_id}/evidence/export")
def export_evidence(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    items = storage.list_evidence_items(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    lines = ["# 证据清单", ""]
    for index, item in enumerate(items, start=1):
        required_label = "必需" if item["required"] else "非必需"
        file_label = item.get("file_name") or "-"
        lines.append(
            f"{index}. {item['name']} | {item['category']} | "
            f"{required_label} | {item['status']} | {file_label}"
        )
    return {"content": "\n".join(lines)}


def _cross_examination_draft(items: list[dict]) -> dict:
    uploaded = [item for item in items if item.get("file_name")]
    categories = sorted({item.get("category", "") for item in items if item.get("category")})
    return {
        "真实性": (
            f"已上传 {len(uploaded)} 份证据，建议核对原件与扫描件一致性；"
            "未上传原件或扫描件的证据需在质证时说明来源与保管过程。"
            if uploaded
            else "暂无已上传证据，真实性核对暂无法开展。"
        ),
        "合法性": (
            "需逐项确认证据来源、取得方式与形式要件，"
            "对录音、聊天记录、照片等电子证据应核验原始载体与完整性。"
        ),
        "关联性": (
            f"现有证据覆盖：{'、'.join(categories) if categories else '暂无分类'}；"
            "应结合证明目的核对每项证据与争议焦点的对应关系。"
        ),
        "说明": "以上为 AI 初稿，需由承办律师结合原件与案件事实审核后使用。",
    }


@router.post("/{case_id}/evidence/analysis")
def analyze_evidence(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    items = storage.list_evidence_items(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    guide = EVIDENCE_CATEGORY_GUIDE.get(case.get("skill_id", ""), [])
    present_categories = {item.get("category", "") for item in items}
    missing = [
        entry
        for entry in guide
        if entry["category"] not in present_categories
    ]
    timeline = [
        {
            "id": item["id"],
            "name": item["name"],
            "category": item.get("category", ""),
            "status": item.get("status", ""),
            "file_name": item.get("file_name"),
            "created_at": item.get("created_at", ""),
        }
        for item in items
    ]
    weaknesses = [
        {
            "evidence_id": item["id"],
            "name": item["name"],
            "issue": "必填证据未上传",
        }
        for item in items
        if item.get("required") and not item.get("file_name")
    ]
    return {
        "case_id": case_id,
        "skill_id": case.get("skill_id", ""),
        "missing": missing,
        "timeline": timeline,
        "weaknesses": weaknesses,
        "cross_examination": _cross_examination_draft(items),
        "source": "rules",
        "needs_human_review": True,
        "generated_at": storage.now_iso(),
    }


@router.post("/{case_id}/evidence/{evidence_id}/file")
async def upload_evidence_file(
    case_id: str,
    evidence_id: str,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    item = _ensure_evidence(evidence_id, case_id, principal)

    original_name = Path(file.filename or "").name
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="unsupported file type")

    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="file too large")

    tenant_segment = _safe_segment(principal.tenant_id)
    case_segment = _safe_segment(case_id)
    evidence_segment = _safe_segment(evidence_id)
    safe_name = f"{uuid.uuid4().hex}{extension}"
    relative_path = (
        f"data/uploads/{tenant_segment}/{case_segment}/"
        f"{evidence_segment}/{safe_name}"
    )
    target_dir = UPLOAD_ROOT / tenant_segment / case_segment / evidence_segment
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / safe_name
    target.write_bytes(content)

    updated = storage.mark_evidence_uploaded(
        evidence_id,
        case_id,
        principal.tenant_id,
        principal.id,
        relative_path,
        original_name,
    )
    if updated is None:
        target.unlink(missing_ok=True)
        raise HTTPException(status_code=404, detail="evidence not found")

    analysis_block = _analyze_file_content(extension, content, original_name)
    if analysis_block:
        updated = storage.update_evidence_item(
            evidence_id,
            case_id,
            {"note": _replace_ai_blocks(item.get("note", ""), analysis_block)},
            principal.tenant_id,
            principal.id,
        )

    old_path = item.get("file_path")
    if old_path and old_path != relative_path:
        _delete_upload_file(old_path)
    return updated


@router.post("/{case_id}/evidence/{evidence_id}/analyze")
def analyze_evidence_file(
    case_id: str,
    evidence_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    item = _ensure_evidence(evidence_id, case_id, principal)
    file_path = item.get("file_path")
    if not file_path:
        raise HTTPException(status_code=400, detail="证据尚未上传文件")
    try:
        target = _upload_disk_path(file_path)
    except HTTPException:
        raise HTTPException(status_code=404, detail="证据文件不存在")
    if not target.is_file():
        raise HTTPException(status_code=404, detail="证据文件不存在")
    extension = target.suffix.lower()
    content = target.read_bytes()
    filename = item.get("file_name") or target.name
    analysis_block = _analyze_file_content(extension, content, filename)
    if analysis_block is None:
        raise HTTPException(status_code=400, detail="该文件类型暂不支持 AI 分析")
    updated = storage.update_evidence_item(
        evidence_id,
        case_id,
        {"note": _replace_ai_blocks(item.get("note", ""), analysis_block)},
        principal.tenant_id,
        principal.id,
    )
    return updated
