"""M7 team collaboration, tasks and internal knowledge base."""

import io
import re
import uuid
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app import storage
from app.agents.team_agents import (
    TEAM_AGENT_CATALOG,
    TeamAgentRun,
    TeamOrchestratorAgent,
    TeamRoleAgent,
)
from app.security import (
    Principal,
    mask_phone,
    normalize_phone,
    phone_digest,
    require_user,
)
from app.uploads import (
    ALLOWED_EXTENSIONS,
    MAX_UPLOAD_BYTES,
    delete_upload_file,
    safe_segment,
    save_upload,
    upload_disk_path,
)


router = APIRouter(prefix="/api", tags=["team"])
team_orchestrator = TeamOrchestratorAgent()

MEMBER_ROLE_PATTERN = "^(主办律师|协办律师|助理|行政|外部专家)$"
TASK_STATUS_PATTERN = "^(open|in_progress|completed)$"
TASK_PRIORITY_PATTERN = "^(low|normal|high)$"
KNOWLEDGE_CATEGORY_PATTERN = "^(标准模板|胜诉案例|法院口径|办案指引|案例沉淀|其他)$"
KNOWLEDGE_STATUS_PATTERN = "^(draft|published|archived)$"

ADMIN_ROLES = {"主办律师", "行政"}


class MemberCreate(BaseModel):
    phone: str = Field(min_length=11, max_length=20)
    name: str = Field(default="", max_length=80)
    role: str = Field(default="协办律师", pattern=MEMBER_ROLE_PATTERN)


class MemberUpdate(BaseModel):
    role: str = Field(pattern=MEMBER_ROLE_PATTERN)


class TaskCreate(BaseModel):
    case_id: str | None = None
    title: str = Field(min_length=1, max_length=200)
    description: str = Field(default="", max_length=5000)
    priority: str = Field(default="normal", pattern=TASK_PRIORITY_PATTERN)
    due_at: str | None = Field(default=None, max_length=40)
    assignee_id: str | None = None


class TaskUpdate(BaseModel):
    case_id: str | None = None
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    priority: str | None = Field(default=None, pattern=TASK_PRIORITY_PATTERN)
    status: str | None = Field(default=None, pattern=TASK_STATUS_PATTERN)
    due_at: str | None = Field(default=None, max_length=40)
    assignee_id: str | None = None


class CommentCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    mentions: list[str] = Field(default_factory=list)


class KnowledgeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    category: str = Field(default="其他", pattern=KNOWLEDGE_CATEGORY_PATTERN)
    content: str = Field(default="", max_length=50000)
    tags: list[str] = Field(default_factory=list)
    status: str = Field(default="published", pattern=KNOWLEDGE_STATUS_PATTERN)


class KnowledgeUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    category: str | None = Field(default=None, pattern=KNOWLEDGE_CATEGORY_PATTERN)
    content: str | None = Field(default=None, max_length=50000)
    tags: list[str] | None = None
    status: str | None = Field(default=None, pattern=KNOWLEDGE_STATUS_PATTERN)


class TeamAgentCommand(BaseModel):
    command: str = Field(min_length=1, max_length=4000)
    case_id: str | None = None
    persist: bool = True


def _ensure_member(principal: Principal) -> dict:
    return storage.ensure_team_member(principal.tenant_id, principal.id)


def _require_admin(principal: Principal) -> dict:
    member = _ensure_member(principal)
    if member.get("role") not in ADMIN_ROLES:
        raise HTTPException(status_code=403, detail="仅主办律师或行政可执行此操作")
    return member


def _member_view(member: dict) -> dict:
    view = dict(member)
    view["phone"] = mask_phone(member.get("phone") or "")
    return view


def _task_view(task: dict) -> dict:
    view = dict(task)
    if task.get("assignee_id"):
        user = storage.get_user(task["assignee_id"])
        view["assignee_name"] = (user or {}).get("name") or mask_phone(
            (user or {}).get("phone") or ""
        )
    creator = storage.get_user(task.get("created_by", ""))
    view["creator_name"] = (creator or {}).get("name") or ""
    return view


def _split_tags(raw: str) -> list[str]:
    return [item.strip() for item in re.split(r"[,，]", raw or "") if item.strip()]


def _extract_file_text(file_name: str, data: bytes) -> str:
    extension = Path(file_name).suffix.lower()
    try:
        if extension in {".txt", ".md"}:
            return data.decode("utf-8", errors="replace")
        if extension == ".docx":
            return _extract_docx_text(data)
        if extension == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(data))
            return "\n".join((page.extract_text() or "") for page in reader.pages)
    except Exception:
        return ""
    return ""


def _extract_docx_text(data: bytes) -> str:
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        xml_content = archive.read("word/document.xml")
    root = ET.fromstring(xml_content)
    text_namespace = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
    paragraphs = []
    for paragraph in root.iter(f"{text_namespace}p"):
        paragraphs.append(
            "".join(node.text or "" for node in paragraph.iter(f"{text_namespace}t"))
        )
    return "\n".join(paragraphs)


def _knowledge_file_fields(file_name: str, data: bytes, relative_path: str) -> dict:
    return {
        "file_name": file_name,
        "file_path": relative_path,
        "file_type": Path(file_name).suffix.lower(),
        "file_size": len(data),
    }


async def _read_knowledge_upload(file: UploadFile) -> tuple[str, bytes]:
    original_name = (file.filename or "").split("\\")[-1].split("/")[-1]
    extension = Path(original_name).suffix.lower()
    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持 txt/md/pdf/docx 文件")
    content = await file.read()
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="文件不能超过 20MB")
    return original_name, content


def _validate_task_links(case_id: str | None, assignee_id: str | None, principal: Principal):
    if case_id and not storage.get_case(case_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="关联案件不存在")
    if assignee_id and not storage.get_team_member(principal.tenant_id, assignee_id):
        raise HTTPException(status_code=422, detail="指派人不是团队成员")


def _persist_agent_artifacts(
    run: TeamAgentRun,
    payload: TeamAgentCommand,
    principal: Principal,
    members: list[dict],
) -> dict:
    if not payload.persist:
        return {"tasks": [], "knowledge_articles": []}
    role_to_member = {}
    for member in members:
        role_to_member.setdefault(member.get("role"), member.get("user_id"))
    tasks = []
    for item in run.artifacts.get("tasks", []):
        assignee_id = role_to_member.get(item.get("assignee_role")) or item.get("assignee_id")
        task = storage.create_team_task(
            principal.tenant_id,
            {
                "case_id": payload.case_id,
                "created_by": principal.id,
                "assignee_id": assignee_id,
                "title": item.get("title", "智能协作任务")[:200],
                "description": item.get("description", "")[:5000],
                "priority": item.get("priority", "normal"),
                "status": "open",
            },
        )
        tasks.append(task)
    knowledge = run.artifacts.get("knowledge") or []
    if isinstance(knowledge, dict):
        knowledge = [knowledge]
    articles = []
    for item in knowledge:
        article = storage.create_knowledge_article(
            principal.tenant_id,
            principal.id,
            {
                "title": item.get("title", "智能协作结论")[:200],
                "category": item.get("category", "办案指引"),
                "content": item.get("content", "")[:50000],
                "tags": item.get("tags", []),
                "status": "published",
            },
        )
        articles.append(article)
    return {"tasks": tasks, "knowledge_articles": articles}


@router.get("/team/members")
def list_team_members(principal: Principal = Depends(require_user)):
    _ensure_member(principal)
    members = storage.list_team_members(principal.tenant_id)
    return {"members": [_member_view(member) for member in members]}


@router.get("/team/agents")
def list_team_agents(principal: Principal = Depends(require_user)):
    _ensure_member(principal)
    members = storage.list_team_members(principal.tenant_id)
    return {
        "agents": TEAM_AGENT_CATALOG,
        "members": [_member_view(member) for member in members],
    }


@router.post("/team/agents/run")
def run_team_agents(
    payload: TeamAgentCommand,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    if payload.case_id and not storage.get_case(
        payload.case_id, principal.tenant_id, principal.id
    ):
        raise HTTPException(status_code=404, detail="关联案件不存在")
    members = storage.list_team_members(principal.tenant_id)
    run = team_orchestrator.run(
        payload.command,
        {"members": members, "case_id": payload.case_id},
    )
    persisted = _persist_agent_artifacts(run, payload, principal, members)
    return {"run": run.to_dict(), "persisted": persisted}


@router.post("/team/agents/{agent_id}/run")
def run_single_team_agent(
    agent_id: str,
    payload: TeamAgentCommand,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    catalog_item = next(
        (item for item in TEAM_AGENT_CATALOG if item["id"] == agent_id),
        None,
    )
    if catalog_item is None:
        raise HTTPException(status_code=404, detail="智能客服不存在")
    if payload.case_id and not storage.get_case(
        payload.case_id, principal.tenant_id, principal.id
    ):
        raise HTTPException(status_code=404, detail="关联案件不存在")
    members = storage.list_team_members(principal.tenant_id)
    member = next(
        (item for item in members if item.get("role") == catalog_item["role"]),
        None,
    )
    agent = TeamRoleAgent(role=catalog_item["role"], member=member)
    result = agent.run(
        payload.command,
        {"members": members, "case_id": payload.case_id},
    )
    run = TeamAgentRun(
        final_answer=result.markdown,
        trace=[
            {
                "agent": result.agent_name,
                "role": catalog_item["role"],
                "summary": result.summary,
                "markdown": result.markdown,
                "citations": result.citations,
                "risk_level": result.risk_level,
            }
        ],
        citations=result.citations,
        risk_level=result.risk_level,
        artifacts=result.artifacts,
        plan=[
            {
                "role": catalog_item["role"],
                "instruction": catalog_item["description"],
                "reason": "指定智能客服",
            }
        ],
    )
    persisted = _persist_agent_artifacts(run, payload, principal, members)
    return {"run": run.to_dict(), "persisted": persisted}


@router.post("/team/members", status_code=201)
def add_team_member(
    payload: MemberCreate,
    principal: Principal = Depends(require_user),
):
    _require_admin(principal)
    phone = normalize_phone(payload.phone)
    if storage.get_user_by_phone(phone):
        raise HTTPException(status_code=409, detail="该手机号已注册，无法重复添加")
    member = storage.create_team_member(
        principal.tenant_id,
        principal.id,
        phone,
        phone_digest(phone),
        payload.name,
        payload.role,
    )
    return {"member": _member_view(member)}


@router.put("/team/members/{user_id}")
def update_team_member(
    user_id: str,
    payload: MemberUpdate,
    principal: Principal = Depends(require_user),
):
    _require_admin(principal)
    member = storage.update_team_member_role(
        principal.tenant_id,
        user_id,
        payload.role,
    )
    if member is None:
        raise HTTPException(status_code=404, detail="团队成员不存在")
    return {"member": _member_view(member)}


@router.get("/team/tasks")
def list_team_tasks(
    case_id: str | None = None,
    assignee_id: str | None = None,
    status: str | None = None,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    if status and status not in {"open", "in_progress", "completed"}:
        raise HTTPException(status_code=422, detail="任务状态无效")
    tasks = storage.list_team_tasks(
        principal.tenant_id,
        case_id=case_id,
        assignee_id=assignee_id,
        status=status,
    )
    return {"tasks": [_task_view(task) for task in tasks]}


@router.post("/team/tasks", status_code=201)
def create_team_task(
    payload: TaskCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    _validate_task_links(payload.case_id, payload.assignee_id, principal)
    task = storage.create_team_task(
        principal.tenant_id,
        {
            **payload.model_dump(),
            "created_by": principal.id,
        },
    )
    return {"task": _task_view(task)}


@router.put("/team/tasks/{task_id}")
def update_team_task(
    task_id: str,
    payload: TaskUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    existing = storage.get_team_task(task_id, principal.tenant_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    fields = {key: value for key, value in payload.model_dump().items() if value is not None}
    if "case_id" in fields or "assignee_id" in fields:
        _validate_task_links(
            fields.get("case_id", existing.get("case_id")),
            fields.get("assignee_id", existing.get("assignee_id")),
            principal,
        )
    if "status" in fields:
        fields["completed_at"] = storage.now_iso() if fields["status"] == "completed" else None
    task = storage.update_team_task(task_id, principal.tenant_id, fields)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"task": _task_view(task)}


@router.delete("/team/tasks/{task_id}", status_code=204)
def delete_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    if not storage.delete_team_task(task_id, principal.tenant_id):
        raise HTTPException(status_code=404, detail="任务不存在")
    return None


def _task_status_action(
    task_id: str,
    principal: Principal,
    status: str,
    approval: str | None = None,
):
    _ensure_member(principal)
    existing = storage.get_team_task(task_id, principal.tenant_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    fields = {"status": status}
    fields["completed_at"] = storage.now_iso() if status == "completed" else None
    if approval:
        fields["approval_status"] = approval
    task = storage.update_team_task(task_id, principal.tenant_id, fields)
    return {"task": _task_view(task)}


@router.post("/team/tasks/{task_id}/complete")
def complete_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    return _task_status_action(task_id, principal, "completed")


@router.post("/team/tasks/{task_id}/reopen")
def reopen_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    return _task_status_action(task_id, principal, "open")


@router.post("/team/tasks/{task_id}/approve")
def approve_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    return _task_status_action(task_id, principal, "completed", "approved")


@router.post("/team/tasks/{task_id}/reject")
def reject_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    existing = storage.get_team_task(task_id, principal.tenant_id)
    if existing is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    task = storage.update_team_task(
        task_id,
        principal.tenant_id,
        {"approval_status": "rejected"},
    )
    return {"task": _task_view(task)}


@router.post("/team/tasks/{task_id}/comments", status_code=201)
def add_task_comment(
    task_id: str,
    payload: CommentCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    task = storage.get_team_task(task_id, principal.tenant_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    comment = storage.add_task_comment(
        task_id,
        principal.tenant_id,
        principal.id,
        payload.content,
        payload.mentions,
    )
    return {"comment": comment}


@router.get("/team/tasks/{task_id}/comments")
def list_task_comments(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    task = storage.get_team_task(task_id, principal.tenant_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    return {"comments": storage.list_task_comments(task_id, principal.tenant_id)}


@router.post("/team/tasks/{task_id}/export")
def export_team_task(
    task_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    task = storage.get_team_task(task_id, principal.tenant_id)
    if task is None:
        raise HTTPException(status_code=404, detail="任务不存在")
    view = _task_view(task)
    comments = storage.list_task_comments(task_id, principal.tenant_id)
    case = None
    if task.get("case_id"):
        case = storage.get_case(
            task["case_id"],
            principal.tenant_id,
            principal.id,
        )
    status_labels = {"open": "进行中", "in_progress": "处理中", "completed": "已完成"}
    priority_labels = {"low": "低", "normal": "中", "high": "高"}
    approval_labels = {
        "none": "未审批",
        "pending": "待审批",
        "approved": "已通过",
        "rejected": "已驳回",
    }
    lines = [
        "# 任务报告",
        "",
        f"**任务**：{task.get('title', '')}",
        f"**状态**：{status_labels.get(task.get('status'), task.get('status', ''))}",
        f"**优先级**：{priority_labels.get(task.get('priority'), task.get('priority', ''))}",
        f"**审批**：{approval_labels.get(task.get('approval_status'), task.get('approval_status', ''))}",
        f"**指派**：{view.get('assignee_name') or '未指派'}",
        f"**创建人**：{view.get('creator_name') or ''}",
        f"**关联案件**：{(case or {}).get('title') or '未关联'}",
        f"**创建时间**：{task.get('created_at') or ''}",
        f"**完成时间**：{task.get('completed_at') or '未完成'}",
        f"**截止时间**：{task.get('due_at') or '未设置'}",
    ]
    if task.get("description"):
        lines.extend(["", "## 任务说明", "", task.get("description", "")])
    if comments:
        lines.extend(["", "## 评论记录", ""])
        for comment in comments:
            author = comment.get("name") or comment.get("author_id") or "成员"
            lines.append(f"- {author}（{comment.get('created_at') or ''}）：{comment.get('content') or ''}")
    lines.extend(
        [
            "",
            "---",
            "> 本报告由我的法律助手自动导出，用于团队留档，不构成正式法律意见。",
        ]
    )
    return {
        "content": "\n".join(lines),
        "filename": f"task-{task_id}.md",
    }


@router.get("/team/knowledge")
def list_knowledge(
    q: str = "",
    category: str | None = None,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    articles = storage.list_knowledge_articles(
        principal.tenant_id,
        q=q.strip() or None,
        category=category,
    )
    views = []
    for article in articles:
        view = dict(article)
        author = storage.get_user(article.get("author_id", ""))
        view["author_name"] = (author or {}).get("name") or ""
        views.append(view)
    return {"articles": views}


@router.post("/team/knowledge", status_code=201)
def create_knowledge(
    payload: KnowledgeCreate,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.create_knowledge_article(
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )
    return {"article": article}


@router.get("/team/knowledge/{article_id}")
def get_knowledge(
    article_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.get_knowledge_article(article_id, principal.tenant_id)
    if article is None:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return {"article": article}


@router.put("/team/knowledge/{article_id}")
def update_knowledge(
    article_id: str,
    payload: KnowledgeUpdate,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    fields = {key: value for key, value in payload.model_dump().items() if value is not None}
    article = storage.update_knowledge_article(
        article_id,
        principal.tenant_id,
        fields,
        principal.id,
    )
    if article is None:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return {"article": article}


@router.delete("/team/knowledge/{article_id}", status_code=204)
def delete_knowledge(
    article_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.get_knowledge_article(article_id, principal.tenant_id)
    if article and article.get("file_path"):
        delete_upload_file(article.get("file_path"))
    if not storage.delete_knowledge_article(article_id, principal.tenant_id):
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return None


@router.post("/team/knowledge/upload", status_code=201)
async def upload_knowledge_file(
    title: str = Form(..., min_length=1, max_length=200),
    category: str = Form(default="其他"),
    tags: str = Form(default=""),
    status: str = Form(default="published"),
    content: str = Form(default="", max_length=50000),
    file: UploadFile = File(...),
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    if category not in {"标准模板", "胜诉案例", "法院口径", "办案指引", "案例沉淀", "其他"}:
        raise HTTPException(status_code=422, detail="知识分类无效")
    if status not in {"draft", "published", "archived"}:
        raise HTTPException(status_code=422, detail="知识状态无效")
    original_name, data = await _read_knowledge_upload(file)
    extracted = _extract_file_text(original_name, data).strip()
    final_content = (content.strip() or extracted or f"已上传文件：{original_name}，暂无可用正文。")[:50000]
    segment = uuid.uuid4().hex
    relative_dir = f"data/uploads/{safe_segment(principal.tenant_id)}/knowledge/{segment}"
    relative_path = save_upload(relative_dir, original_name, data)
    try:
        article = storage.create_knowledge_article(
            principal.tenant_id,
            principal.id,
            {
                "title": title.strip(),
                "category": category,
                "content": final_content,
                "tags": _split_tags(tags),
                "status": status,
                **_knowledge_file_fields(original_name, data, relative_path),
            },
        )
    except Exception:
        delete_upload_file(relative_path)
        raise
    return {"article": article}


@router.post("/team/knowledge/{article_id}/file", status_code=200)
async def attach_knowledge_file(
    article_id: str,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.get_knowledge_article(article_id, principal.tenant_id)
    if article is None:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    original_name, data = await _read_knowledge_upload(file)
    segment = uuid.uuid4().hex
    relative_dir = f"data/uploads/{safe_segment(principal.tenant_id)}/knowledge/{segment}"
    relative_path = save_upload(relative_dir, original_name, data)
    fields = _knowledge_file_fields(original_name, data, relative_path)
    if not (article.get("content") or "").strip():
        fields["content"] = _extract_file_text(original_name, data).strip()[:50000]
    try:
        updated = storage.update_knowledge_file(
            article_id,
            principal.tenant_id,
            fields,
        )
    except Exception:
        delete_upload_file(relative_path)
        raise
    if updated is None:
        delete_upload_file(relative_path)
        raise HTTPException(status_code=404, detail="知识条目不存在")
    old_path = article.get("file_path")
    if old_path and old_path != updated.get("file_path"):
        delete_upload_file(old_path)
    return {"article": updated}


@router.get("/team/knowledge/{article_id}/file")
def download_knowledge_file(
    article_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.get_knowledge_article(article_id, principal.tenant_id)
    if article is None or not article.get("file_path"):
        raise HTTPException(status_code=404, detail="知识附件不存在")
    try:
        file_path = upload_disk_path(article["file_path"])
    except ValueError:
        raise HTTPException(status_code=404, detail="知识附件不存在")
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="知识附件不存在")
    return FileResponse(
        file_path,
        media_type="application/octet-stream",
        filename=article.get("file_name") or "attachment",
    )


@router.get("/team/knowledge/{article_id}/versions")
def list_knowledge_versions(
    article_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    article = storage.get_knowledge_article(article_id, principal.tenant_id)
    if article is None:
        raise HTTPException(status_code=404, detail="知识条目不存在")
    return {"versions": storage.list_knowledge_versions(article_id, principal.tenant_id)}


@router.post("/cases/{case_id}/knowledge/extract")
def extract_case_knowledge(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_member(principal)
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    closures = storage.list_case_closures(case_id, principal.tenant_id, principal.id)
    closure = closures[0] if closures else None
    result = (closure or {}).get("result", "其他")
    category = "胜诉案例" if result == "胜诉" else "案例沉淀"
    summary = case.get("summary") or {}
    lines = [
        f"案由：{case.get('cause') or ''}",
        f"裁判结果：{result}",
    ]
    if closure and closure.get("report"):
        lines.append(f"结案报告：{closure.get('report')}")
    if summary:
        lines.append(f"案情要点：{summary}")
    tags = [tag for tag in (case.get("cause"), result) if tag]
    article = storage.create_knowledge_article(
        principal.tenant_id,
        principal.id,
        {
            "title": f"{case.get('title', '')} 结案经验",
            "category": category,
            "content": "\n".join(lines),
            "tags": tags,
            "source_case_id": case_id,
        },
    )
    storage.add_case_audit(
        case_id,
        "knowledge_extracted",
        principal.id,
        {"article_id": article["id"]},
    )
    return {"article": article}
