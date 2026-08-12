import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import (
    Boolean,
    Float,
    JSON,
    Column,
    ForeignKey,
    Index,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    create_engine,
    delete,
    func,
    insert,
    select,
    update,
)
from sqlalchemy.engine import Engine

from app.config import settings


metadata = MetaData()

tenants = Table(
    "tenants",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("name", String(120), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
)

users = Table(
    "users",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("phone", String(20), nullable=False, unique=True),
    Column("phone_hash", String(64), nullable=False, unique=True),
    Column("name", String(80), nullable=False, server_default=""),
    Column("trust_level", String(20), nullable=False, server_default="实名"),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_users_tenant", "tenant_id"),
)

verification_codes = Table(
    "verification_codes",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("phone", String(20), nullable=False),
    Column("code_hash", String(64), nullable=False),
    Column("purpose", String(20), nullable=False, server_default="login"),
    Column("expires_at", String(40), nullable=False),
    Column("consumed_at", String(40), nullable=True),
    Column("attempts", Integer, nullable=False, server_default="0"),
    Column("created_at", String(40), nullable=False),
    Index("idx_vc_phone_created", "phone", "created_at"),
)

cases = Table(
    "cases",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("title", String(120), nullable=False),
    Column("skill_id", String(40), nullable=False, server_default=""),
    Column("stage", String(20), nullable=False, server_default="描述中"),
    Column("lifecycle_stage", String(20), nullable=False, server_default="接待"),
    Column("cause", String(120), nullable=False, server_default=""),
    Column("amount", String(40), nullable=False, server_default=""),
    Column("jurisdiction", String(200), nullable=False, server_default=""),
    Column("assigned_lawyer", String(80), nullable=False, server_default=""),
    Column("summary", JSON, nullable=False, default=dict),
    Column("status", String(20), nullable=False, server_default="active"),
    Column("created_by", String(32), nullable=False),
    Column("updated_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Column("archived_at", String(40), nullable=True),
    Index("idx_cases_owner", "tenant_id", "user_id"),
    Index("idx_cases_updated", "updated_at"),
)

case_parties = Table(
    "case_parties",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("role", String(20), nullable=False),
    Column("name", String(200), nullable=False),
    Column("name_normalized", String(200), nullable=False),
    Column("contact", String(200), nullable=False, server_default=""),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_parties_owner", "tenant_id", "user_id", "case_id"),
    Index("idx_case_parties_name", "tenant_id", "name_normalized"),
)

case_deadlines = Table(
    "case_deadlines",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("deadline_type", String(30), nullable=False),
    Column("title", String(200), nullable=False),
    Column("due_at", String(40), nullable=False),
    Column("remind_days_before", Integer, nullable=False, server_default="7"),
    Column("status", String(20), nullable=False, server_default="pending"),
    Column("completed_at", String(40), nullable=True),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_deadlines_owner", "tenant_id", "user_id", "case_id"),
)

case_milestones = Table(
    "case_milestones",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("milestone_type", String(30), nullable=False),
    Column("title", String(200), nullable=False),
    Column("due_at", String(40), nullable=False),
    Column("note", Text, nullable=False, server_default=""),
    Column("status", String(20), nullable=False, server_default="pending"),
    Column("completed_at", String(40), nullable=True),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_milestones_owner", "tenant_id", "user_id", "case_id"),
)

case_closures = Table(
    "case_closures",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("result", String(20), nullable=False),
    Column("report", Text, nullable=False, server_default=""),
    Column("archived_checklist", JSON, nullable=False, default=list),
    Column("closed_at", String(40), nullable=False),
    Column("created_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_closures_owner", "tenant_id", "user_id", "case_id"),
)

clients = Table(
    "clients",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("name", String(200), nullable=False),
    Column("contact", String(200), nullable=False, server_default=""),
    Column("company", String(200), nullable=False, server_default=""),
    Column("source", String(60), nullable=False, server_default=""),
    Column("notes", Text, nullable=False, server_default=""),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_clients_owner", "tenant_id", "user_id"),
)

research_notes = Table(
    "research_notes",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("case_id", String(32), nullable=True),
    Column("title", String(200), nullable=False),
    Column("content", Text, nullable=False),
    Column("tags", JSON, nullable=False, default=list),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_research_notes_owner", "tenant_id", "user_id"),
)

time_entries = Table(
    "time_entries",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("case_id", String(32), nullable=True),
    Column("entry_date", String(40), nullable=False),
    Column("hours", Float, nullable=False, server_default="0"),
    Column("rate", Float, nullable=False, server_default="0"),
    Column("fee_type", String(30), nullable=False, server_default="hourly"),
    Column("note", Text, nullable=False, server_default=""),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_time_entries_owner", "tenant_id", "user_id"),
)

evidence_items = Table(
    "evidence_items",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("name", String(200), nullable=False),
    Column("category", String(80), nullable=False),
    Column("required", Boolean, nullable=False, server_default="0"),
    Column("note", Text, nullable=False, server_default=""),
    Column("file_name", String(255), nullable=True),
    Column("file_path", String(500), nullable=True),
    Column("status", String(20), nullable=False, server_default="pending"),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_evidence_owner", "tenant_id", "user_id", "case_id"),
)

case_audits = Table(
    "case_audits",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("action", String(40), nullable=False),
    Column("operator_id", String(32), nullable=False),
    Column("changes", JSON, nullable=False, default=dict),
    Column("created_at", String(40), nullable=False),
    Index("idx_case_audits_case", "case_id"),
)

chats = Table(
    "chats",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), nullable=True),
    Column("user_id", String(32), nullable=True),
    Column("guest_id", String(64), nullable=True),
    Column("case_id", String(32), nullable=True),
    Column("title", String(120), nullable=False, server_default="新会话"),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_chats_owner", "tenant_id", "user_id", "guest_id"),
    Index("idx_chats_updated", "updated_at"),
)

messages = Table(
    "messages",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("chat_id", String(32), ForeignKey("chats.id", ondelete="CASCADE"), nullable=False),
    Column("role", String(20), nullable=False),
    Column("content", Text, nullable=False),
    Column("meta", JSON, nullable=False, default=dict),
    Column("created_at", String(40), nullable=False),
    Index("idx_messages_chat", "chat_id", "id"),
)

skills = Table(
    "skills",
    metadata,
    Column("id", String(40), primary_key=True),
    Column("name", String(80), nullable=False),
    Column("version", String(20), nullable=False),
    Column("source", String(120), nullable=False, server_default="official"),
    Column("description", Text, nullable=False, server_default=""),
    Column("manifest", JSON, nullable=False, default=dict),
    Column("enabled", Boolean, nullable=False, server_default="1"),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
)

tenant_skill_settings = Table(
    "tenant_skill_settings",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("skill_id", String(40), nullable=False),
    Column("enabled", Boolean, nullable=False),
    Column("updated_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("uq_tenant_skill", "tenant_id", "skill_id", unique=True),
)

skill_audits = Table(
    "skill_audits",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("tenant_id", String(32), nullable=True),
    Column("skill_id", String(40), nullable=False),
    Column("action", String(40), nullable=False),
    Column("operator_id", String(32), nullable=False),
    Column("changes", JSON, nullable=False, default=dict),
    Column("created_at", String(40), nullable=False),
    Index("idx_skill_audits_tenant", "tenant_id", "skill_id"),
)

document_drafts = Table(
    "document_drafts",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("skill_id", String(40), nullable=False),
    Column("doc_type", String(80), nullable=False),
    Column("title", String(200), nullable=False),
    Column("content", Text, nullable=False),
    Column("status", String(20), nullable=False, server_default="pending_review"),
    Column("completeness", JSON, nullable=False, default=dict),
    Column("source", String(20), nullable=False, server_default="rules"),
    Column("risk_level", String(10), nullable=False, server_default="低"),
    Column("citations", JSON, nullable=False, default=list),
    Column("unverified_citations", JSON, nullable=False, default=list),
    Column("needs_human_review", Boolean, nullable=False, server_default="1"),
    Column("feedback", Text, nullable=False, server_default=""),
    Column("reviewed_by", String(32), nullable=True),
    Column("reviewed_at", String(40), nullable=True),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_drafts_owner", "tenant_id", "user_id", "case_id"),
)

document_audits = Table(
    "document_audits",
    metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("document_id", String(32), ForeignKey("document_drafts.id", ondelete="CASCADE"), nullable=False),
    Column("action", String(40), nullable=False),
    Column("operator_id", String(32), nullable=False),
    Column("changes", JSON, nullable=False, default=dict),
    Column("created_at", String(40), nullable=False),
    Index("idx_document_audits_document", "document_id"),
)

case_process_nodes = Table(
    "case_process_nodes",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("skill_id", String(40), nullable=False),
    Column("node_key", String(60), nullable=False),
    Column("title", String(120), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("materials", JSON, nullable=False, default=list),
    Column("deadline_days", Integer, nullable=False, server_default="0"),
    Column("deadline_at", String(40), nullable=True),
    Column("sort_order", Integer, nullable=False, server_default="0"),
    Column("stage", String(20), nullable=False, server_default="描述中"),
    Column("status", String(20), nullable=False, server_default="pending"),
    Column("completed_at", String(40), nullable=True),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_process_nodes_owner", "tenant_id", "user_id", "case_id"),
)

support_tickets = Table(
    "support_tickets",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), nullable=True),
    Column("user_id", String(32), nullable=True),
    Column("case_id", String(32), nullable=True),
    Column("subject", String(160), nullable=False),
    Column("description", Text, nullable=False),
    Column("priority", String(20), nullable=False, server_default="normal"),
    Column("status", String(20), nullable=False, server_default="open"),
    Column("assigned_to", String(80), nullable=True),
    Column("resolution", Text, nullable=False, server_default=""),
    Column("created_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Column("resolved_at", String(40), nullable=True),
    Index("idx_tickets_owner", "tenant_id", "user_id"),
)

feedback_items = Table(
    "feedback_items",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), nullable=True),
    Column("user_id", String(32), nullable=True),
    Column("case_id", String(32), nullable=True),
    Column("target_type", String(30), nullable=False),
    Column("target_id", String(60), nullable=True),
    Column("rating", Integer, nullable=False),
    Column("category", String(40), nullable=False, server_default=""),
    Column("comment", Text, nullable=False, server_default=""),
    Column("created_at", String(40), nullable=False),
    Index("idx_feedback_owner", "tenant_id", "user_id"),
)

case_analysis_reports = Table(
    "case_analysis_reports",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), ForeignKey("cases.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("report_type", String(30), nullable=False),
    Column("title", String(200), nullable=False),
    Column("content", JSON, nullable=False, default=dict),
    Column("source", String(20), nullable=False, server_default="rules"),
    Column("needs_human_review", Boolean, nullable=False, server_default="1"),
    Column("created_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_analysis_owner", "tenant_id", "user_id", "case_id"),
)

team_members = Table(
    "team_members",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("user_id", String(32), ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
    Column("role", String(20), nullable=False, server_default="协办律师"),
    Column("status", String(20), nullable=False, server_default="active"),
    Column("created_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("uq_team_member", "tenant_id", "user_id", unique=True),
)

case_tasks = Table(
    "case_tasks",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("case_id", String(32), nullable=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("created_by", String(32), nullable=False),
    Column("assignee_id", String(32), nullable=True),
    Column("title", String(200), nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("priority", String(20), nullable=False, server_default="normal"),
    Column("status", String(20), nullable=False, server_default="open"),
    Column("due_at", String(40), nullable=True),
    Column("approval_status", String(20), nullable=False, server_default="none"),
    Column("completed_at", String(40), nullable=True),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_case_tasks_owner", "tenant_id", "case_id"),
)

task_comments = Table(
    "task_comments",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("task_id", String(32), ForeignKey("case_tasks.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("author_id", String(32), nullable=False),
    Column("content", Text, nullable=False),
    Column("mentions", JSON, nullable=False, default=list),
    Column("created_at", String(40), nullable=False),
    Index("idx_task_comments_task", "task_id"),
)

knowledge_articles = Table(
    "knowledge_articles",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("author_id", String(32), nullable=False),
    Column("title", String(200), nullable=False),
    Column("category", String(30), nullable=False, server_default="其他"),
    Column("content", Text, nullable=False, server_default=""),
    Column("tags", JSON, nullable=False, default=list),
    Column("file_name", String(255), nullable=True),
    Column("file_path", String(500), nullable=True),
    Column("file_type", String(50), nullable=True),
    Column("file_size", Integer, nullable=True),
    Column("source_case_id", String(32), nullable=True),
    Column("version", Integer, nullable=False, server_default="1"),
    Column("status", String(20), nullable=False, server_default="published"),
    Column("created_at", String(40), nullable=False),
    Column("updated_at", String(40), nullable=False),
    Index("idx_knowledge_owner", "tenant_id"),
)

knowledge_versions = Table(
    "knowledge_versions",
    metadata,
    Column("id", String(32), primary_key=True),
    Column("article_id", String(32), ForeignKey("knowledge_articles.id", ondelete="CASCADE"), nullable=False),
    Column("tenant_id", String(32), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
    Column("version", Integer, nullable=False),
    Column("title", String(200), nullable=False),
    Column("content", Text, nullable=False, server_default=""),
    Column("tags", JSON, nullable=False, default=list),
    Column("file_name", String(255), nullable=True),
    Column("file_path", String(500), nullable=True),
    Column("file_type", String(50), nullable=True),
    Column("file_size", Integer, nullable=True),
    Column("updated_by", String(32), nullable=False),
    Column("created_at", String(40), nullable=False),
    Index("idx_knowledge_versions_article", "article_id"),
)


_engine: Engine | None = None
_engine_key: str | None = None


def resolve_db_path() -> Path:
    return Path(os.environ.get("MY_LEGAL_DB") or settings.db_path)


def _database_url() -> str:
    env_url = os.environ.get("MY_LEGAL_DATABASE_URL")
    if env_url is not None:
        return env_url
    return settings.database_url


def get_engine() -> Engine:
    global _engine, _engine_key
    url = _database_url()
    key = url or str(resolve_db_path())
    if _engine is not None and _engine_key == key:
        return _engine
    if _engine is not None:
        _engine.dispose()
    if url:
        _engine = create_engine(url, pool_pre_ping=True)
    else:
        path = resolve_db_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        _engine = create_engine(
            f"sqlite:///{path}",
            connect_args={"check_same_thread": False},
        )
    _engine_key = key
    return _engine


def init_db():
    metadata.create_all(get_engine())
    _seed_official_skills()


def _seed_official_skills():
    from app.skills import load_manifests

    for manifest in load_manifests():
        upsert_skill(manifest)


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return uuid.uuid4().hex


def row_to_dict(row) -> dict:
    if row is None:
        return {}
    return {key: value for key, value in row.items()}


def list_chats(tenant_id: str | None = None, user_id: str | None = None, guest_id: str | None = None) -> list[dict]:
    stmt = select(chats).order_by(chats.c.updated_at.desc())
    if tenant_id:
        stmt = stmt.where(chats.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(chats.c.user_id == user_id)
    if guest_id:
        stmt = stmt.where(chats.c.guest_id == guest_id)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def _chat_owner_filters(stmt, tenant_id=None, user_id=None, guest_id=None):
    if tenant_id:
        stmt = stmt.where(chats.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(chats.c.user_id == user_id)
    if guest_id:
        stmt = stmt.where(chats.c.guest_id == guest_id)
    return stmt


def get_chat(
    chat_id: str,
    tenant_id: str | None = None,
    user_id: str | None = None,
    guest_id: str | None = None,
) -> dict | None:
    stmt = _chat_owner_filters(
        select(chats).where(chats.c.id == chat_id),
        tenant_id,
        user_id,
        guest_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def create_chat(
    title: str = "新会话",
    tenant_id: str | None = None,
    user_id: str | None = None,
    guest_id: str | None = None,
    case_id: str | None = None,
) -> dict:
    chat_id = new_id()
    timestamp = now_iso()
    values = {
        "id": chat_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "guest_id": guest_id,
        "case_id": case_id,
        "title": title,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(chats).values(**values))
    return get_chat(chat_id, tenant_id, user_id, guest_id)


def touch_chat(chat_id: str, title: str | None = None):
    values = {"updated_at": now_iso()}
    if title:
        values["title"] = title
    with get_engine().begin() as conn:
        conn.execute(update(chats).where(chats.c.id == chat_id).values(**values))


def list_messages(chat_id: str) -> list[dict]:
    stmt = select(messages).where(messages.c.chat_id == chat_id).order_by(messages.c.id)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def add_message(chat_id: str, role: str, content: str, meta: dict | None = None) -> dict:
    values = {
        "chat_id": chat_id,
        "role": role,
        "content": content,
        "meta": meta or {},
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        result = conn.execute(insert(messages).values(**values))
        message_id = result.inserted_primary_key[0]
    touch_chat(chat_id)
    with get_engine().connect() as conn:
        row = conn.execute(select(messages).where(messages.c.id == message_id)).mappings().first()
    return row_to_dict(row)


def get_or_create_tenant(name: str) -> dict:
    tenant_id = new_id()
    timestamp = now_iso()
    with get_engine().begin() as conn:
        existing = conn.execute(select(tenants).where(tenants.c.name == name)).mappings().first()
        if existing:
            return row_to_dict(existing)
        conn.execute(
            insert(tenants).values(
                id=tenant_id,
                name=name,
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
    return get_tenant(tenant_id)


def get_tenant(tenant_id: str) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(select(tenants).where(tenants.c.id == tenant_id)).mappings().first()
    return row_to_dict(row) if row else None


def get_user_by_phone(phone: str) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(select(users).where(users.c.phone == phone)).mappings().first()
    return row_to_dict(row) if row else None


def get_user(user_id: str) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(select(users).where(users.c.id == user_id)).mappings().first()
    return row_to_dict(row) if row else None


def create_user(tenant_id: str, phone: str, phone_hash: str, name: str = "") -> dict:
    user_id = new_id()
    timestamp = now_iso()
    values = {
        "id": user_id,
        "tenant_id": tenant_id,
        "phone": phone,
        "phone_hash": phone_hash,
        "name": name,
        "trust_level": "实名",
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(users).values(**values))
        conn.execute(
            insert(team_members).values(
                id=new_id(),
                tenant_id=tenant_id,
                user_id=user_id,
                role="主办律师",
                status="active",
                created_by=user_id,
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
    return get_user(user_id)


def create_verification_code(phone: str, code_hash: str, expires_at: str, purpose: str = "login") -> dict:
    values = {
        "phone": phone,
        "code_hash": code_hash,
        "purpose": purpose,
        "expires_at": expires_at,
        "attempts": 0,
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        result = conn.execute(insert(verification_codes).values(**values))
        code_id = result.inserted_primary_key[0]
    with get_engine().connect() as conn:
        row = conn.execute(
            select(verification_codes).where(verification_codes.c.id == code_id)
        ).mappings().first()
    return row_to_dict(row)


def latest_verification_code(phone: str, purpose: str = "login") -> dict | None:
    stmt = (
        select(verification_codes)
        .where(verification_codes.c.phone == phone, verification_codes.c.purpose == purpose)
        .order_by(verification_codes.c.created_at.desc(), verification_codes.c.id.desc())
        .limit(1)
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def mark_verification_code_consumed(code_id: int):
    with get_engine().begin() as conn:
        conn.execute(
            update(verification_codes)
            .where(verification_codes.c.id == code_id)
            .values(consumed_at=now_iso())
        )


def increment_verification_code_attempts(code_id: int):
    with get_engine().begin() as conn:
        conn.execute(
            update(verification_codes)
            .where(verification_codes.c.id == code_id)
            .values(attempts=verification_codes.c.attempts + 1)
        )


def count_verification_codes_since(phone: str, since_iso: str) -> int:
    stmt = select(verification_codes.c.id).where(
        verification_codes.c.phone == phone,
        verification_codes.c.created_at >= since_iso,
    )
    with get_engine().connect() as conn:
        return len(conn.execute(stmt).all())


def create_case(payload: dict, tenant_id: str, user_id: str) -> dict:
    case_id = new_id()
    timestamp = now_iso()
    values = {
        "id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "title": payload["title"],
        "skill_id": payload.get("skill_id", ""),
        "stage": payload.get("stage", "描述中"),
        "lifecycle_stage": payload.get("lifecycle_stage", "接待"),
        "cause": payload.get("cause", ""),
        "amount": payload.get("amount", ""),
        "jurisdiction": payload.get("jurisdiction", ""),
        "assigned_lawyer": payload.get("assigned_lawyer", ""),
        "summary": payload.get("summary", {}),
        "status": payload.get("status", "active"),
        "created_by": user_id,
        "updated_by": user_id,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(cases).values(**values))
    return get_case(case_id, tenant_id, user_id)


def _case_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(cases.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(cases.c.user_id == user_id)
    return stmt


def get_case(case_id: str, tenant_id: str, user_id: str) -> dict | None:
    stmt = _case_owner_filters(
        select(cases).where(cases.c.id == case_id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_cases(tenant_id: str, user_id: str, status: str | None = None) -> list[dict]:
    stmt = _case_owner_filters(
        select(cases).order_by(cases.c.updated_at.desc()),
        tenant_id,
        user_id,
    )
    if status:
        stmt = stmt.where(cases.c.status == status)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_case(
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
    operator_id: str,
) -> dict | None:
    allowed = {
        "title",
        "skill_id",
        "stage",
        "lifecycle_stage",
        "cause",
        "amount",
        "jurisdiction",
        "assigned_lawyer",
        "summary",
        "status",
        "archived_at",
    }
    fields = {key: value for key, value in payload.items() if key in allowed and value is not None}
    fields["updated_by"] = operator_id
    fields["updated_at"] = now_iso()
    stmt = _case_owner_filters(
        update(cases).where(cases.c.id == case_id).values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_case(case_id, tenant_id, user_id)


def delete_case(case_id: str, tenant_id: str, user_id: str) -> bool:
    with get_engine().begin() as conn:
        conn.execute(delete(case_audits).where(case_audits.c.case_id == case_id))
        stmt = _case_owner_filters(
            delete(cases).where(cases.c.id == case_id),
            tenant_id,
            user_id,
        )
        result = conn.execute(stmt)
        return result.rowcount > 0


def _evidence_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(evidence_items.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(evidence_items.c.user_id == user_id)
    return stmt


def list_evidence_items(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _evidence_owner_filters(
        select(evidence_items)
        .where(evidence_items.c.case_id == case_id)
        .order_by(evidence_items.c.created_at.asc(), evidence_items.c.id.asc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def get_evidence_item(
    evidence_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _evidence_owner_filters(
        select(evidence_items).where(
            evidence_items.c.id == evidence_id,
            evidence_items.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def create_evidence_item(
    case_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    evidence_id = new_id()
    timestamp = now_iso()
    values = {
        "id": evidence_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": case_id,
        "name": payload["name"],
        "category": payload.get("category", ""),
        "required": bool(payload.get("required", False)),
        "note": payload.get("note", ""),
        "file_name": None,
        "file_path": None,
        "status": "pending",
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(evidence_items).values(**values))
    return get_evidence_item(evidence_id, case_id, tenant_id, user_id)


def update_evidence_item(
    evidence_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"name", "category", "required", "note"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _evidence_owner_filters(
        update(evidence_items)
        .where(
            evidence_items.c.id == evidence_id,
            evidence_items.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_evidence_item(evidence_id, case_id, tenant_id, user_id)


def delete_evidence_item(
    evidence_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    stmt = _evidence_owner_filters(
        delete(evidence_items).where(
            evidence_items.c.id == evidence_id,
            evidence_items.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def mark_evidence_uploaded(
    evidence_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
    file_path: str,
    file_name: str,
) -> dict | None:
    stmt = _evidence_owner_filters(
        update(evidence_items)
        .where(
            evidence_items.c.id == evidence_id,
            evidence_items.c.case_id == case_id,
        )
        .values(
            file_path=file_path,
            file_name=file_name,
            status="uploaded",
            updated_at=now_iso(),
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_evidence_item(evidence_id, case_id, tenant_id, user_id)


def _party_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_parties.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_parties.c.user_id == user_id)
    return stmt


def create_case_party(
    case_id: str,
    tenant_id: str,
    user_id: str,
    role: str,
    name: str,
    name_normalized: str,
    contact: str = "",
) -> dict:
    party_id = new_id()
    timestamp = now_iso()
    values = {
        "id": party_id,
        "case_id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "role": role,
        "name": name,
        "name_normalized": name_normalized,
        "contact": contact,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_parties).values(**values))
    return get_case_party(party_id, case_id, tenant_id, user_id)


def get_case_party(
    party_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _party_owner_filters(
        select(case_parties).where(
            case_parties.c.id == party_id,
            case_parties.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_case_parties(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _party_owner_filters(
        select(case_parties)
        .where(case_parties.c.case_id == case_id)
        .order_by(case_parties.c.created_at, case_parties.c.id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_case_party(
    party_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"role", "name", "name_normalized", "contact"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _party_owner_filters(
        update(case_parties)
        .where(
            case_parties.c.id == party_id,
            case_parties.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_case_party(party_id, case_id, tenant_id, user_id)


def delete_case_party(
    party_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    stmt = _party_owner_filters(
        delete(case_parties).where(
            case_parties.c.id == party_id,
            case_parties.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


OPPOSITE_ROLES = {
    "原告": ("被告", "被申请人"),
    "申请人": ("被告", "被申请人"),
    "被告": ("原告", "申请人"),
    "被申请人": ("原告", "申请人"),
}


def find_party_conflicts(
    tenant_id: str,
    user_id: str,
    name_normalized: str,
    role: str,
    exclude_case_id: str | None = None,
) -> list[dict]:
    target = OPPOSITE_ROLES.get(role)
    if not target:
        return []
    stmt = (
        select(case_parties, cases.c.title)
        .join(cases, cases.c.id == case_parties.c.case_id)
        .where(
            case_parties.c.tenant_id == tenant_id,
            case_parties.c.name_normalized == name_normalized,
            case_parties.c.role.in_(target),
            cases.c.status == "active",
        )
    )
    if user_id:
        stmt = stmt.where(case_parties.c.user_id == user_id)
    if exclude_case_id:
        stmt = stmt.where(case_parties.c.case_id != exclude_case_id)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [
        {
            "party_id": row["id"],
            "case_id": row["case_id"],
            "case_title": row["title"],
            "role": row["role"],
            "name": row["name"],
        }
        for row in rows
    ]


def _deadline_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_deadlines.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_deadlines.c.user_id == user_id)
    return stmt


def create_case_deadline(
    case_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    deadline_id = new_id()
    timestamp = now_iso()
    values = {
        "id": deadline_id,
        "case_id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "deadline_type": payload["deadline_type"],
        "title": payload["title"],
        "due_at": payload["due_at"],
        "remind_days_before": payload.get("remind_days_before", 7),
        "status": "pending",
        "completed_at": None,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_deadlines).values(**values))
    return get_case_deadline(deadline_id, case_id, tenant_id, user_id)


def get_case_deadline(
    deadline_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _deadline_owner_filters(
        select(case_deadlines).where(
            case_deadlines.c.id == deadline_id,
            case_deadlines.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_case_deadlines(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _deadline_owner_filters(
        select(case_deadlines)
        .where(case_deadlines.c.case_id == case_id)
        .order_by(case_deadlines.c.due_at, case_deadlines.c.id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_case_deadline(
    deadline_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"deadline_type", "title", "due_at", "remind_days_before", "status", "completed_at"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _deadline_owner_filters(
        update(case_deadlines)
        .where(
            case_deadlines.c.id == deadline_id,
            case_deadlines.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_case_deadline(deadline_id, case_id, tenant_id, user_id)


def complete_case_deadline(
    deadline_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    return update_case_deadline(
        deadline_id,
        case_id,
        {"status": "done", "completed_at": now_iso()},
        tenant_id,
        user_id,
    )


def delete_case_deadline(
    deadline_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    stmt = _deadline_owner_filters(
        delete(case_deadlines).where(
            case_deadlines.c.id == deadline_id,
            case_deadlines.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _milestone_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_milestones.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_milestones.c.user_id == user_id)
    return stmt


def create_case_milestone(
    case_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    milestone_id = new_id()
    timestamp = now_iso()
    values = {
        "id": milestone_id,
        "case_id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "milestone_type": payload["milestone_type"],
        "title": payload["title"],
        "due_at": payload["due_at"],
        "note": payload.get("note", ""),
        "status": "pending",
        "completed_at": None,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_milestones).values(**values))
    return get_case_milestone(milestone_id, case_id, tenant_id, user_id)


def get_case_milestone(
    milestone_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _milestone_owner_filters(
        select(case_milestones).where(
            case_milestones.c.id == milestone_id,
            case_milestones.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_case_milestones(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _milestone_owner_filters(
        select(case_milestones)
        .where(case_milestones.c.case_id == case_id)
        .order_by(case_milestones.c.due_at, case_milestones.c.id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_case_milestone(
    milestone_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"milestone_type", "title", "due_at", "note", "status", "completed_at"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _milestone_owner_filters(
        update(case_milestones)
        .where(
            case_milestones.c.id == milestone_id,
            case_milestones.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_case_milestone(milestone_id, case_id, tenant_id, user_id)


def complete_case_milestone(
    milestone_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    return update_case_milestone(
        milestone_id,
        case_id,
        {"status": "done", "completed_at": now_iso()},
        tenant_id,
        user_id,
    )


def delete_case_milestone(
    milestone_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    stmt = _milestone_owner_filters(
        delete(case_milestones).where(
            case_milestones.c.id == milestone_id,
            case_milestones.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _closure_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_closures.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_closures.c.user_id == user_id)
    return stmt


def create_case_closure(
    case_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
    operator_id: str,
) -> dict:
    closure_id = new_id()
    timestamp = now_iso()
    values = {
        "id": closure_id,
        "case_id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "result": payload["result"],
        "report": payload.get("report", ""),
        "archived_checklist": payload.get("archived_checklist", []),
        "closed_at": timestamp,
        "created_by": operator_id,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_closures).values(**values))
    return get_case_closure(closure_id, case_id, tenant_id, user_id)


def get_case_closure(
    closure_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _closure_owner_filters(
        select(case_closures).where(
            case_closures.c.id == closure_id,
            case_closures.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_case_closures(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _closure_owner_filters(
        select(case_closures)
        .where(case_closures.c.case_id == case_id)
        .order_by(case_closures.c.created_at, case_closures.c.id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def delete_case_closure(
    closure_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    stmt = _closure_owner_filters(
        delete(case_closures).where(
            case_closures.c.id == closure_id,
            case_closures.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _analysis_report_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_analysis_reports.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_analysis_reports.c.user_id == user_id)
    return stmt


def create_case_analysis_report(
    case_id: str,
    tenant_id: str,
    user_id: str,
    report_type: str,
    title: str,
    content: dict,
    operator_id: str,
    source: str = "rules",
    needs_human_review: bool = True,
) -> dict:
    report_id = new_id()
    timestamp = now_iso()
    values = {
        "id": report_id,
        "case_id": case_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "report_type": report_type,
        "title": title,
        "content": content,
        "source": source,
        "needs_human_review": needs_human_review,
        "created_by": operator_id,
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_analysis_reports).values(**values))
    return get_case_analysis_report(report_id, case_id, tenant_id, user_id)


def get_case_analysis_report(
    report_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _analysis_report_owner_filters(
        select(case_analysis_reports).where(
            case_analysis_reports.c.id == report_id,
            case_analysis_reports.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_case_analysis_reports(
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> list[dict]:
    stmt = _analysis_report_owner_filters(
        select(case_analysis_reports)
        .where(case_analysis_reports.c.case_id == case_id)
        .order_by(case_analysis_reports.c.created_at.desc(), case_analysis_reports.c.id.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def get_team_member(tenant_id: str, user_id: str) -> dict | None:
    stmt = (
        select(
            team_members.c.id,
            team_members.c.tenant_id,
            team_members.c.user_id,
            team_members.c.role,
            team_members.c.status,
            team_members.c.created_at,
            users.c.phone,
            users.c.name,
        )
        .join(users, users.c.id == team_members.c.user_id)
        .where(
            team_members.c.tenant_id == tenant_id,
            team_members.c.user_id == user_id,
        )
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_team_members(tenant_id: str) -> list[dict]:
    stmt = (
        select(
            team_members.c.id,
            team_members.c.tenant_id,
            team_members.c.user_id,
            team_members.c.role,
            team_members.c.status,
            team_members.c.created_at,
            users.c.phone,
            users.c.name,
        )
        .join(users, users.c.id == team_members.c.user_id)
        .where(
            team_members.c.tenant_id == tenant_id,
            team_members.c.status == "active",
        )
        .order_by(team_members.c.created_at, team_members.c.id)
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def ensure_team_member(tenant_id: str, user_id: str) -> dict:
    member = get_team_member(tenant_id, user_id)
    if member:
        return member
    existing = list_team_members(tenant_id)
    role = "主办律师" if not existing else "协办律师"
    member_id = new_id()
    timestamp = now_iso()
    with get_engine().begin() as conn:
        conn.execute(
            insert(team_members).values(
                id=member_id,
                tenant_id=tenant_id,
                user_id=user_id,
                role=role,
                status="active",
                created_by=user_id,
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
    return get_team_member(tenant_id, user_id)


def create_team_member(
    tenant_id: str,
    operator_id: str,
    phone: str,
    phone_hash: str,
    name: str,
    role: str,
) -> dict:
    user_id = new_id()
    timestamp = now_iso()
    with get_engine().begin() as conn:
        conn.execute(
            insert(users).values(
                id=user_id,
                tenant_id=tenant_id,
                phone=phone,
                phone_hash=phone_hash,
                name=name,
                trust_level="团队",
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
        conn.execute(
            insert(team_members).values(
                id=new_id(),
                tenant_id=tenant_id,
                user_id=user_id,
                role=role,
                status="active",
                created_by=operator_id,
                created_at=timestamp,
                updated_at=timestamp,
            )
        )
    return get_team_member(tenant_id, user_id)


def update_team_member_role(tenant_id: str, user_id: str, role: str) -> dict | None:
    with get_engine().begin() as conn:
        result = conn.execute(
            update(team_members)
            .where(
                team_members.c.tenant_id == tenant_id,
                team_members.c.user_id == user_id,
            )
            .values(role=role, updated_at=now_iso())
        )
        if result.rowcount == 0:
            return None
    return get_team_member(tenant_id, user_id)


def list_team_tasks(
    tenant_id: str,
    case_id: str | None = None,
    assignee_id: str | None = None,
    status: str | None = None,
) -> list[dict]:
    stmt = select(case_tasks).where(case_tasks.c.tenant_id == tenant_id)
    if case_id:
        stmt = stmt.where(case_tasks.c.case_id == case_id)
    if assignee_id:
        stmt = stmt.where(case_tasks.c.assignee_id == assignee_id)
    if status:
        stmt = stmt.where(case_tasks.c.status == status)
    stmt = stmt.order_by(case_tasks.c.created_at.desc(), case_tasks.c.id.desc())
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def get_team_task(task_id: str, tenant_id: str) -> dict | None:
    stmt = select(case_tasks).where(
        case_tasks.c.id == task_id,
        case_tasks.c.tenant_id == tenant_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def create_team_task(tenant_id: str, payload: dict) -> dict:
    task_id = new_id()
    timestamp = now_iso()
    values = {
        "id": task_id,
        "case_id": payload.get("case_id"),
        "tenant_id": tenant_id,
        "created_by": payload.get("created_by"),
        "assignee_id": payload.get("assignee_id"),
        "title": payload.get("title", ""),
        "description": payload.get("description", ""),
        "priority": payload.get("priority", "normal"),
        "status": payload.get("status", "open"),
        "due_at": payload.get("due_at"),
        "approval_status": "none",
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_tasks).values(**values))
    return get_team_task(task_id, tenant_id)


def update_team_task(task_id: str, tenant_id: str, fields: dict) -> dict | None:
    if not fields:
        return get_team_task(task_id, tenant_id)
    fields["updated_at"] = now_iso()
    stmt = (
        update(case_tasks)
        .where(case_tasks.c.id == task_id, case_tasks.c.tenant_id == tenant_id)
        .values(**fields)
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        if result.rowcount == 0:
            return None
    return get_team_task(task_id, tenant_id)


def delete_team_task(task_id: str, tenant_id: str) -> bool:
    stmt = delete(case_tasks).where(
        case_tasks.c.id == task_id,
        case_tasks.c.tenant_id == tenant_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def add_task_comment(
    task_id: str,
    tenant_id: str,
    author_id: str,
    content: str,
    mentions: list[str],
) -> dict:
    comment_id = new_id()
    timestamp = now_iso()
    values = {
        "id": comment_id,
        "task_id": task_id,
        "tenant_id": tenant_id,
        "author_id": author_id,
        "content": content,
        "mentions": mentions,
        "created_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(task_comments).values(**values))
    with get_engine().connect() as conn:
        row = conn.execute(
            select(task_comments).where(task_comments.c.id == comment_id)
        ).mappings().first()
    return row_to_dict(row)


def list_task_comments(task_id: str, tenant_id: str) -> list[dict]:
    stmt = (
        select(task_comments, users.c.name)
        .join(users, users.c.id == task_comments.c.author_id)
        .where(
            task_comments.c.task_id == task_id,
            task_comments.c.tenant_id == tenant_id,
        )
        .order_by(task_comments.c.created_at, task_comments.c.id)
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def create_knowledge_article(tenant_id: str, author_id: str, payload: dict) -> dict:
    article_id = new_id()
    timestamp = now_iso()
    values = {
        "id": article_id,
        "tenant_id": tenant_id,
        "author_id": author_id,
        "title": payload.get("title", ""),
        "category": payload.get("category", "其他"),
        "content": payload.get("content", ""),
        "tags": payload.get("tags", []),
        "file_name": payload.get("file_name"),
        "file_path": payload.get("file_path"),
        "file_type": payload.get("file_type"),
        "file_size": payload.get("file_size"),
        "source_case_id": payload.get("source_case_id"),
        "version": 1,
        "status": payload.get("status", "published"),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(knowledge_articles).values(**values))
    return get_knowledge_article(article_id, tenant_id)


def get_knowledge_article(article_id: str, tenant_id: str) -> dict | None:
    stmt = select(knowledge_articles).where(
        knowledge_articles.c.id == article_id,
        knowledge_articles.c.tenant_id == tenant_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_knowledge_articles(
    tenant_id: str,
    q: str | None = None,
    category: str | None = None,
) -> list[dict]:
    stmt = (
        select(knowledge_articles)
        .where(knowledge_articles.c.tenant_id == tenant_id)
        .order_by(knowledge_articles.c.updated_at.desc(), knowledge_articles.c.id.desc())
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    items = [row_to_dict(row) for row in rows]
    if category:
        items = [item for item in items if item.get("category") == category]
    if q:
        query = q.lower()
        items = [
            item
            for item in items
            if query in item.get("title", "").lower()
            or query in item.get("content", "").lower()
            or query in " ".join(item.get("tags") or []).lower()
        ]
    return items


def update_knowledge_article(
    article_id: str,
    tenant_id: str,
    fields: dict,
    operator_id: str,
) -> dict | None:
    existing = get_knowledge_article(article_id, tenant_id)
    if existing is None:
        return None
    timestamp = now_iso()
    with get_engine().begin() as conn:
        conn.execute(
            insert(knowledge_versions).values(
                id=new_id(),
                article_id=article_id,
                tenant_id=tenant_id,
                version=existing.get("version", 1),
                title=existing.get("title", ""),
                content=existing.get("content", ""),
                tags=existing.get("tags", []),
                file_name=existing.get("file_name"),
                file_path=existing.get("file_path"),
                file_type=existing.get("file_type"),
                file_size=existing.get("file_size"),
                updated_by=operator_id,
                created_at=timestamp,
            )
        )
        conn.execute(
            update(knowledge_articles)
            .where(
                knowledge_articles.c.id == article_id,
                knowledge_articles.c.tenant_id == tenant_id,
            )
            .values(**fields, version=existing.get("version", 1) + 1, updated_at=timestamp)
        )
    return get_knowledge_article(article_id, tenant_id)


def update_knowledge_file(
    article_id: str,
    tenant_id: str,
    fields: dict,
) -> dict | None:
    """Update attachment metadata without creating a new version snapshot."""
    if not fields:
        return get_knowledge_article(article_id, tenant_id)
    fields["updated_at"] = now_iso()
    stmt = (
        update(knowledge_articles)
        .where(
            knowledge_articles.c.id == article_id,
            knowledge_articles.c.tenant_id == tenant_id,
        )
        .values(**fields)
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        if result.rowcount == 0:
            return None
    return get_knowledge_article(article_id, tenant_id)


def delete_knowledge_article(article_id: str, tenant_id: str) -> bool:
    stmt = delete(knowledge_articles).where(
        knowledge_articles.c.id == article_id,
        knowledge_articles.c.tenant_id == tenant_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def list_knowledge_versions(article_id: str, tenant_id: str) -> list[dict]:
    stmt = (
        select(knowledge_versions)
        .where(
            knowledge_versions.c.article_id == article_id,
            knowledge_versions.c.tenant_id == tenant_id,
        )
        .order_by(knowledge_versions.c.version.desc())
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def _client_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(clients.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(clients.c.user_id == user_id)
    return stmt


def create_client(tenant_id: str, user_id: str, payload: dict) -> dict:
    client_id = new_id()
    timestamp = now_iso()
    values = {
        "id": client_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "name": payload["name"],
        "contact": payload.get("contact", ""),
        "company": payload.get("company", ""),
        "source": payload.get("source", ""),
        "notes": payload.get("notes", ""),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(clients).values(**values))
    return get_client(client_id, tenant_id, user_id)


def get_client(client_id: str, tenant_id: str, user_id: str) -> dict | None:
    stmt = _client_owner_filters(
        select(clients).where(clients.c.id == client_id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_clients(tenant_id: str, user_id: str) -> list[dict]:
    stmt = _client_owner_filters(
        select(clients).order_by(clients.c.updated_at.desc(), clients.c.id.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_client(
    client_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"name", "contact", "company", "source", "notes"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _client_owner_filters(
        update(clients).where(clients.c.id == client_id).values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_client(client_id, tenant_id, user_id)


def delete_client(client_id: str, tenant_id: str, user_id: str) -> bool:
    stmt = _client_owner_filters(
        delete(clients).where(clients.c.id == client_id),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _research_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(research_notes.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(research_notes.c.user_id == user_id)
    return stmt


def create_research_note(tenant_id: str, user_id: str, payload: dict) -> dict:
    note_id = new_id()
    timestamp = now_iso()
    values = {
        "id": note_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": payload.get("case_id"),
        "title": payload["title"],
        "content": payload.get("content", ""),
        "tags": payload.get("tags", []),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(research_notes).values(**values))
    return get_research_note(note_id, tenant_id, user_id)


def get_research_note(note_id: str, tenant_id: str, user_id: str) -> dict | None:
    stmt = _research_owner_filters(
        select(research_notes).where(research_notes.c.id == note_id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_research_notes(tenant_id: str, user_id: str) -> list[dict]:
    stmt = _research_owner_filters(
        select(research_notes).order_by(research_notes.c.updated_at.desc(), research_notes.c.id.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_research_note(
    note_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"case_id", "title", "content", "tags"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    fields["updated_at"] = now_iso()
    stmt = _research_owner_filters(
        update(research_notes).where(research_notes.c.id == note_id).values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_research_note(note_id, tenant_id, user_id)


def delete_research_note(note_id: str, tenant_id: str, user_id: str) -> bool:
    stmt = _research_owner_filters(
        delete(research_notes).where(research_notes.c.id == note_id),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _time_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(time_entries.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(time_entries.c.user_id == user_id)
    return stmt


def create_time_entry(tenant_id: str, user_id: str, payload: dict) -> dict:
    entry_id = new_id()
    timestamp = now_iso()
    values = {
        "id": entry_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": payload.get("case_id"),
        "entry_date": payload["entry_date"],
        "hours": float(payload.get("hours", 0)),
        "rate": float(payload.get("rate", 0)),
        "fee_type": payload.get("fee_type", "hourly"),
        "note": payload.get("note", ""),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(time_entries).values(**values))
    return get_time_entry(entry_id, tenant_id, user_id)


def get_time_entry(entry_id: str, tenant_id: str, user_id: str) -> dict | None:
    stmt = _time_owner_filters(
        select(time_entries).where(time_entries.c.id == entry_id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_time_entries(tenant_id: str, user_id: str) -> list[dict]:
    stmt = _time_owner_filters(
        select(time_entries).order_by(time_entries.c.entry_date.desc(), time_entries.c.id.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_time_entry(
    entry_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"case_id", "entry_date", "hours", "rate", "fee_type", "note"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed and value is not None
    }
    if "hours" in fields:
        fields["hours"] = float(fields["hours"])
    if "rate" in fields:
        fields["rate"] = float(fields["rate"])
    fields["updated_at"] = now_iso()
    stmt = _time_owner_filters(
        update(time_entries).where(time_entries.c.id == entry_id).values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_time_entry(entry_id, tenant_id, user_id)


def delete_time_entry(entry_id: str, tenant_id: str, user_id: str) -> bool:
    stmt = _time_owner_filters(
        delete(time_entries).where(time_entries.c.id == entry_id),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        result = conn.execute(stmt)
        return result.rowcount > 0


def _scoped_count(table, tenant_id: str, user_id: str) -> int:
    stmt = select(func.count()).select_from(table)
    if tenant_id:
        stmt = stmt.where(table.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(table.c.user_id == user_id)
    with get_engine().connect() as conn:
        row = conn.execute(stmt).scalar()
    return int(row or 0)


def time_billing_summary(tenant_id: str, user_id: str) -> dict:
    entries = list_time_entries(tenant_id, user_id)
    total_hours = round(sum(float(item.get("hours") or 0) for item in entries), 2)
    total_amount = round(sum(float(item.get("hours") or 0) * float(item.get("rate") or 0) for item in entries), 2)
    by_fee_type: dict[str, float] = {}
    for item in entries:
        key = item.get("fee_type") or "hourly"
        by_fee_type[key] = round(by_fee_type.get(key, 0) + float(item.get("hours") or 0) * float(item.get("rate") or 0), 2)
    return {
        "total_hours": total_hours,
        "total_amount": total_amount,
        "by_fee_type": by_fee_type,
    }


def module_overview(tenant_id: str, user_id: str) -> dict:
    cases = list_cases(tenant_id, user_id)
    deadlines = []
    for case in cases:
        deadlines.extend(list_case_deadlines(case["id"], tenant_id, user_id))
    overdue = sum(1 for item in deadlines if item.get("status") == "pending" and item.get("due_at") and item["due_at"] < now_iso())
    urgent = sum(1 for item in deadlines if item.get("status") == "pending" and item.get("due_at") and item["due_at"] >= now_iso())
    return {
        "total_cases": len(cases),
        "active_cases": sum(1 for case in cases if case.get("status") == "active"),
        "archived_cases": sum(1 for case in cases if case.get("status") == "archived"),
        "by_stage": lifecycle_stage_counts(tenant_id, user_id),
        "by_result": closure_result_counts(tenant_id, user_id),
        "evidence_total": _scoped_count(evidence_items, tenant_id, user_id),
        "documents_total": _scoped_count(document_drafts, tenant_id, user_id),
        "clients_total": _scoped_count(clients, tenant_id, user_id),
        "research_notes_total": _scoped_count(research_notes, tenant_id, user_id),
        "timesheet_total": _scoped_count(time_entries, tenant_id, user_id),
        "overdue_deadlines": overdue,
        "urgent_deadlines": urgent,
        "recent_cases": cases[:5],
        "recent_clients": list_clients(tenant_id, user_id)[:5],
        "recent_notes": list_research_notes(tenant_id, user_id)[:5],
    }
def add_case_audit(case_id: str, action: str, operator_id: str, changes: dict | None = None) -> dict:
    values = {
        "case_id": case_id,
        "action": action,
        "operator_id": operator_id,
        "changes": changes or {},
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        result = conn.execute(insert(case_audits).values(**values))
        audit_id = result.inserted_primary_key[0]
    with get_engine().connect() as conn:
        row = conn.execute(select(case_audits).where(case_audits.c.id == audit_id)).mappings().first()
    return row_to_dict(row)


def list_case_audits(case_id: str) -> list[dict]:
    stmt = (
        select(case_audits)
        .where(case_audits.c.case_id == case_id)
        .order_by(case_audits.c.id)
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def list_skills() -> list[dict]:
    stmt = select(skills).order_by(skills.c.id)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def get_skill(skill_id: str) -> dict | None:
    with get_engine().connect() as conn:
        row = conn.execute(select(skills).where(skills.c.id == skill_id)).mappings().first()
    return row_to_dict(row) if row else None


def upsert_skill(manifest: dict) -> dict:
    skill_id = manifest.get("id", "")
    timestamp = now_iso()
    existing = get_skill(skill_id)
    if existing is None:
        values = {
            "id": skill_id,
            "name": manifest.get("name", skill_id),
            "version": manifest.get("version", "0.1.0"),
            "source": "official",
            "description": manifest.get("description", ""),
            "manifest": manifest,
            "enabled": True,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        with get_engine().begin() as conn:
            conn.execute(insert(skills).values(**values))
        return get_skill(skill_id)

    old_version = existing.get("version")
    new_version = manifest.get("version", old_version)
    changes = {}
    for key in ("name", "description"):
        if existing.get(key) != manifest.get(key, existing.get(key)):
            changes[key] = {"from": existing.get(key), "to": manifest.get(key)}
    if new_version != old_version:
        changes["version"] = {"from": old_version, "to": new_version}
    if changes:
        fields = {
            "name": manifest.get("name", existing.get("name")),
            "version": new_version,
            "description": manifest.get("description", existing.get("description", "")),
            "manifest": manifest,
            "updated_at": timestamp,
        }
        with get_engine().begin() as conn:
            conn.execute(update(skills).where(skills.c.id == skill_id).values(**fields))
        if "version" in changes:
            add_skill_audit(None, skill_id, "version_update", "system", changes["version"])
    return get_skill(skill_id)


def get_tenant_skill_setting(tenant_id: str, skill_id: str) -> dict | None:
    stmt = select(tenant_skill_settings).where(
        tenant_skill_settings.c.tenant_id == tenant_id,
        tenant_skill_settings.c.skill_id == skill_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def set_tenant_skill_setting(
    tenant_id: str,
    skill_id: str,
    enabled: bool,
    operator_id: str,
) -> dict:
    timestamp = now_iso()
    existing = get_tenant_skill_setting(tenant_id, skill_id)
    if existing is None:
        values = {
            "tenant_id": tenant_id,
            "skill_id": skill_id,
            "enabled": bool(enabled),
            "updated_by": operator_id,
            "created_at": timestamp,
            "updated_at": timestamp,
        }
        with get_engine().begin() as conn:
            conn.execute(insert(tenant_skill_settings).values(**values))
    else:
        with get_engine().begin() as conn:
            conn.execute(
                update(tenant_skill_settings)
                .where(tenant_skill_settings.c.id == existing["id"])
                .values(enabled=bool(enabled), updated_by=operator_id, updated_at=timestamp)
            )
    return get_tenant_skill_setting(tenant_id, skill_id)


def add_skill_audit(
    tenant_id: str | None,
    skill_id: str,
    action: str,
    operator_id: str,
    changes: dict | None = None,
) -> dict:
    values = {
        "tenant_id": tenant_id,
        "skill_id": skill_id,
        "action": action,
        "operator_id": operator_id,
        "changes": changes or {},
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        result = conn.execute(insert(skill_audits).values(**values))
        audit_id = result.inserted_primary_key[0]
    with get_engine().connect() as conn:
        row = conn.execute(select(skill_audits).where(skill_audits.c.id == audit_id)).mappings().first()
    return row_to_dict(row)


def _document_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(document_drafts.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(document_drafts.c.user_id == user_id)
    return stmt


def create_document_draft(
    case_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    draft_id = new_id()
    timestamp = now_iso()
    values = {
        "id": draft_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": case_id,
        "skill_id": payload.get("skill_id", ""),
        "doc_type": payload["doc_type"],
        "title": payload.get("title", payload["doc_type"]),
        "content": payload.get("content", ""),
        "status": payload.get("status", "pending_review"),
        "completeness": payload.get("completeness", {}),
        "source": payload.get("source", "rules"),
        "risk_level": payload.get("risk_level", "低"),
        "citations": payload.get("citations", []),
        "unverified_citations": payload.get("unverified_citations", []),
        "needs_human_review": bool(payload.get("needs_human_review", True)),
        "feedback": payload.get("feedback", ""),
        "reviewed_by": payload.get("reviewed_by"),
        "reviewed_at": payload.get("reviewed_at"),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(document_drafts).values(**values))
    return get_document_draft(draft_id, case_id, tenant_id, user_id)


def get_document_draft(
    document_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _document_owner_filters(
        select(document_drafts).where(
            document_drafts.c.id == document_id,
            document_drafts.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_document_drafts(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _document_owner_filters(
        select(document_drafts)
        .where(document_drafts.c.case_id == case_id)
        .order_by(document_drafts.c.created_at.desc(), document_drafts.c.id.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_document_draft(
    document_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {
        "title",
        "content",
        "status",
        "completeness",
        "source",
        "risk_level",
        "citations",
        "unverified_citations",
        "needs_human_review",
        "feedback",
        "reviewed_by",
        "reviewed_at",
    }
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed
    }
    fields["updated_at"] = now_iso()
    stmt = _document_owner_filters(
        update(document_drafts)
        .where(
            document_drafts.c.id == document_id,
            document_drafts.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_document_draft(document_id, case_id, tenant_id, user_id)


def delete_document_draft(
    document_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> bool:
    with get_engine().begin() as conn:
        conn.execute(delete(document_audits).where(document_audits.c.document_id == document_id))
        stmt = _document_owner_filters(
            delete(document_drafts).where(
                document_drafts.c.id == document_id,
                document_drafts.c.case_id == case_id,
            ),
            tenant_id,
            user_id,
        )
        result = conn.execute(stmt)
        return result.rowcount > 0


def add_document_audit(
    document_id: str,
    action: str,
    operator_id: str,
    changes: dict | None = None,
) -> dict:
    values = {
        "document_id": document_id,
        "action": action,
        "operator_id": operator_id,
        "changes": changes or {},
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        result = conn.execute(insert(document_audits).values(**values))
        audit_id = result.inserted_primary_key[0]
    with get_engine().connect() as conn:
        row = conn.execute(select(document_audits).where(document_audits.c.id == audit_id)).mappings().first()
    return row_to_dict(row)


def list_document_audits(document_id: str) -> list[dict]:
    stmt = (
        select(document_audits)
        .where(document_audits.c.document_id == document_id)
        .order_by(document_audits.c.id)
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def _process_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(case_process_nodes.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(case_process_nodes.c.user_id == user_id)
    return stmt


def list_process_nodes(case_id: str, tenant_id: str, user_id: str) -> list[dict]:
    stmt = _process_owner_filters(
        select(case_process_nodes)
        .where(case_process_nodes.c.case_id == case_id)
        .order_by(case_process_nodes.c.sort_order, case_process_nodes.c.created_at),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def get_process_node(
    node_id: str,
    case_id: str,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    stmt = _process_owner_filters(
        select(case_process_nodes).where(
            case_process_nodes.c.id == node_id,
            case_process_nodes.c.case_id == case_id,
        ),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def create_process_node(case_id: str, tenant_id: str, user_id: str, payload: dict) -> dict:
    node_id = new_id()
    timestamp = now_iso()
    values = {
        "id": node_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": case_id,
        "skill_id": payload.get("skill_id", ""),
        "node_key": payload.get("node_key", ""),
        "title": payload.get("title", ""),
        "description": payload.get("description", ""),
        "materials": payload.get("materials", []),
        "deadline_days": payload.get("deadline_days", 0),
        "deadline_at": payload.get("deadline_at"),
        "sort_order": payload.get("sort_order", 0),
        "stage": payload.get("stage", "描述中"),
        "status": payload.get("status", "pending"),
        "completed_at": payload.get("completed_at"),
        "created_at": timestamp,
        "updated_at": timestamp,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(case_process_nodes).values(**values))
    return get_process_node(node_id, case_id, tenant_id, user_id)


def update_process_node(
    node_id: str,
    case_id: str,
    payload: dict,
    tenant_id: str,
    user_id: str,
) -> dict | None:
    allowed = {"status", "completed_at", "deadline_at", "materials"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed
    }
    fields["updated_at"] = now_iso()
    stmt = _process_owner_filters(
        update(case_process_nodes)
        .where(
            case_process_nodes.c.id == node_id,
            case_process_nodes.c.case_id == case_id,
        )
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_process_node(node_id, case_id, tenant_id, user_id)


def _ticket_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(support_tickets.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(support_tickets.c.user_id == user_id)
    return stmt


def create_support_ticket(
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    ticket_id = new_id()
    timestamp = now_iso()
    values = {
        "id": ticket_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": payload.get("case_id"),
        "subject": payload["subject"],
        "description": payload["description"],
        "priority": payload.get("priority", "normal"),
        "status": "open",
        "assigned_to": None,
        "resolution": "",
        "created_by": user_id,
        "created_at": timestamp,
        "updated_at": timestamp,
        "resolved_at": None,
    }
    with get_engine().begin() as conn:
        conn.execute(insert(support_tickets).values(**values))
    return get_support_ticket(ticket_id, tenant_id, user_id)


def get_support_ticket(ticket_id: str, tenant_id: str, user_id: str) -> dict | None:
    stmt = _ticket_owner_filters(
        select(support_tickets).where(support_tickets.c.id == ticket_id),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return row_to_dict(row) if row else None


def list_support_tickets(tenant_id: str, user_id: str) -> list[dict]:
    stmt = _ticket_owner_filters(
        select(support_tickets).order_by(support_tickets.c.created_at.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def update_support_ticket(
    ticket_id: str,
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict | None:
    allowed = {"status", "priority", "resolution", "assigned_to", "resolved_at"}
    fields = {
        key: value
        for key, value in payload.items()
        if key in allowed
    }
    fields["updated_at"] = now_iso()
    stmt = _ticket_owner_filters(
        update(support_tickets)
        .where(support_tickets.c.id == ticket_id)
        .values(**fields),
        tenant_id,
        user_id,
    )
    with get_engine().begin() as conn:
        conn.execute(stmt)
    return get_support_ticket(ticket_id, tenant_id, user_id)


def _feedback_owner_filters(stmt, tenant_id=None, user_id=None):
    if tenant_id:
        stmt = stmt.where(feedback_items.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(feedback_items.c.user_id == user_id)
    return stmt


def create_feedback(
    tenant_id: str,
    user_id: str,
    payload: dict,
) -> dict:
    feedback_id = new_id()
    values = {
        "id": feedback_id,
        "tenant_id": tenant_id,
        "user_id": user_id,
        "case_id": payload.get("case_id"),
        "target_type": payload["target_type"],
        "target_id": payload.get("target_id"),
        "rating": payload["rating"],
        "category": payload.get("category", ""),
        "comment": payload.get("comment", ""),
        "created_at": now_iso(),
    }
    with get_engine().begin() as conn:
        conn.execute(insert(feedback_items).values(**values))
    with get_engine().connect() as conn:
        row = conn.execute(select(feedback_items).where(feedback_items.c.id == feedback_id)).mappings().first()
    return row_to_dict(row)


def list_feedback(tenant_id: str, user_id: str) -> list[dict]:
    stmt = _feedback_owner_filters(
        select(feedback_items).order_by(feedback_items.c.created_at.desc()),
        tenant_id,
        user_id,
    )
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return [row_to_dict(row) for row in rows]


def _grouped_counts(stmt, tenant_id=None, user_id=None, owner_table=None):
    if tenant_id and owner_table is not None:
        stmt = stmt.where(owner_table.c.tenant_id == tenant_id)
    if user_id and owner_table is not None:
        stmt = stmt.where(owner_table.c.user_id == user_id)
    with get_engine().connect() as conn:
        rows = conn.execute(stmt).mappings().all()
    return {row["key"]: row["count"] for row in rows}


def case_status_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = select(cases.c.status.label("key"), func.count().label("count")).group_by(cases.c.status)
    return _grouped_counts(stmt, tenant_id, user_id, cases)


def case_audit_action_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = (
        select(case_audits.c.action.label("key"), func.count().label("count"))
        .select_from(case_audits)
        .join(cases, cases.c.id == case_audits.c.case_id)
        .group_by(case_audits.c.action)
    )
    if tenant_id:
        stmt = stmt.where(cases.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(cases.c.user_id == user_id)
    return _grouped_counts(stmt)


def lifecycle_stage_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = (
        select(cases.c.lifecycle_stage.label("key"), func.count().label("count"))
        .group_by(cases.c.lifecycle_stage)
    )
    return _grouped_counts(stmt, tenant_id, user_id, cases)


def closure_result_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = (
        select(case_closures.c.result.label("key"), func.count().label("count"))
        .select_from(case_closures)
        .join(cases, cases.c.id == case_closures.c.case_id)
        .group_by(case_closures.c.result)
    )
    if tenant_id:
        stmt = stmt.where(cases.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(cases.c.user_id == user_id)
    return _grouped_counts(stmt)


def document_status_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = select(document_drafts.c.status.label("key"), func.count().label("count")).group_by(document_drafts.c.status)
    return _grouped_counts(stmt, tenant_id, user_id, document_drafts)


def support_status_counts(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = select(support_tickets.c.status.label("key"), func.count().label("count")).group_by(support_tickets.c.status)
    return _grouped_counts(stmt, tenant_id, user_id, support_tickets)


def feedback_summary(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = select(
        func.count().label("count"),
        func.avg(feedback_items.c.rating).label("avg_rating"),
    )
    if tenant_id:
        stmt = stmt.where(feedback_items.c.tenant_id == tenant_id)
    if user_id:
        stmt = stmt.where(feedback_items.c.user_id == user_id)
    with get_engine().connect() as conn:
        row = conn.execute(stmt).mappings().first()
    return {
        "count": int(row["count"] or 0),
        "avg_rating": round(float(row["avg_rating"] or 0), 2),
    }


def skill_audit_counts(tenant_id: str) -> dict:
    stmt = select(skill_audits.c.action.label("key"), func.count().label("count")).group_by(skill_audits.c.action)
    if tenant_id:
        stmt = stmt.where(skill_audits.c.tenant_id == tenant_id)
    return _grouped_counts(stmt)


def feedback_counts_by_category(tenant_id: str, user_id: str | None = None) -> dict:
    stmt = select(feedback_items.c.category.label("key"), func.count().label("count")).group_by(feedback_items.c.category)
    return _grouped_counts(stmt, tenant_id, user_id, feedback_items)
