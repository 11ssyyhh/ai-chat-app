"""将原型 SQLite 数据迁移到 PostgreSQL（或任意 SQLAlchemy 目标库）。

用法：
    python scripts/migrate_sqlite_to_postgres.py --source data/my_legal_assistant.db \
        --target "$MY_LEGAL_DATABASE_URL" [--assign-to-phone 13800138000] [--replace]
"""

import argparse
import json
import os
import re
import sqlite3
import sys
import uuid
from pathlib import Path

from sqlalchemy import create_engine, delete, func, insert, select


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import storage  # noqa: E402
from app.security import mask_phone, phone_digest  # noqa: E402


def parse_json(value, fallback):
    if value is None:
        return fallback
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def ensure_target_user(conn, phone: str):
    existing = (
        conn.execute(select(storage.users).where(storage.users.c.phone == phone))
        .mappings()
        .first()
    )
    if existing:
        return existing["id"], existing["tenant_id"]
    now = storage.now_iso()
    tenant_id = uuid.uuid4().hex
    user_id = uuid.uuid4().hex
    conn.execute(
        insert(storage.tenants).values(
            id=tenant_id,
            name=f"个人空间-{mask_phone(phone)}",
            created_at=now,
            updated_at=now,
        )
    )
    conn.execute(
        insert(storage.users).values(
            id=user_id,
            tenant_id=tenant_id,
            phone=phone,
            phone_hash=phone_digest(phone),
            name="",
            trust_level="实名",
            created_at=now,
            updated_at=now,
        )
    )
    return user_id, tenant_id


def reset_target(conn):
    for table in (storage.messages, storage.chats):
        conn.execute(delete(table))


def migrate(source_path: str, target_url: str, assign_phone: str | None, replace: bool):
    source = sqlite3.connect(source_path)
    source.row_factory = sqlite3.Row

    kwargs = {}
    if not target_url.startswith("sqlite"):
        kwargs["pool_pre_ping"] = True
    engine = create_engine(target_url, **kwargs)
    storage.metadata.create_all(engine)

    owner_ids = None
    if assign_phone:
        digits = re.sub(r"\D", "", assign_phone)
        if not re.fullmatch(r"1[3-9]\d{9}", digits):
            raise SystemExit(f"手机号无效: {assign_phone}")
        assign_phone = digits

    with engine.begin() as conn:
        if replace:
            reset_target(conn)
        else:
            chat_count = conn.execute(select(func.count()).select_from(storage.chats)).scalar()
            if chat_count:
                raise SystemExit("目标库已有数据，请加 --replace 后重试")

        if assign_phone:
            owner_ids = ensure_target_user(conn, assign_phone)
            print(f"旧数据将归属手机号 {mask_phone(assign_phone)}")

        for row in source.execute("SELECT * FROM chats"):
            values = {key: row[key] for key in row.keys()}
            values["tenant_id"] = owner_ids[1] if owner_ids else None
            values["user_id"] = owner_ids[0] if owner_ids else None
            values["guest_id"] = None
            values["case_id"] = None
            conn.execute(insert(storage.chats).values(**values))

        for row in source.execute("SELECT * FROM messages"):
            values = {key: row[key] for key in row.keys()}
            values["meta"] = parse_json(values.get("meta"), {})
            conn.execute(insert(storage.messages).values(**values))

    report = {}
    with engine.connect() as conn:
        for table in (storage.chats, storage.messages):
            source_count = source.execute(f"SELECT COUNT(*) FROM {table.name}").fetchone()[0]
            target_count = conn.execute(select(func.count()).select_from(table)).scalar()
            report[table.name] = (source_count, target_count)
            if source_count != target_count:
                raise RuntimeError(f"{table.name} 迁移数量不一致: {source_count} -> {target_count}")

    source.close()
    print("迁移完成：")
    for table_name, (source_count, target_count) in report.items():
        print(f"  {table_name}: {source_count} -> {target_count}")
    if owner_ids is None:
        print("提示：旧数据未指定归属用户，暂时不会出现在任何用户列表中；可用 --assign-to-phone 认领。")
    print("提示：旧版「项目落地」projects/documents 数据已按需求忽略，不再迁移。")


def main():
    parser = argparse.ArgumentParser(description="SQLite 到 PostgreSQL 数据迁移")
    parser.add_argument("--source", default="data/my_legal_assistant.db", help="旧 SQLite 文件")
    parser.add_argument("--target", default="", help="目标 SQLAlchemy URL，缺省读取 MY_LEGAL_DATABASE_URL")
    parser.add_argument("--assign-to-phone", default="", help="将旧项目/会话归属到该手机号")
    parser.add_argument("--replace", action="store_true", help="清空目标表后重新迁移")
    args = parser.parse_args()

    target = args.target or os.environ.get("MY_LEGAL_DATABASE_URL", "")
    if not target:
        raise SystemExit("缺少 --target 或 MY_LEGAL_DATABASE_URL")
    migrate(args.source, target, args.assign_to_phone or None, args.replace)


if __name__ == "__main__":
    main()
