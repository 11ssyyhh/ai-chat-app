import os
import sqlite3
import subprocess
import sys
from pathlib import Path

from sqlalchemy import create_engine, func, inspect, select

from app.storage import chats, messages, users


ROOT = Path(__file__).resolve().parents[1]


def _create_old_db(path):
    conn = sqlite3.connect(path)
    conn.executescript(
        """
        CREATE TABLE projects (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL DEFAULT '',
            app_type TEXT NOT NULL DEFAULT '对话式AI',
            data_types TEXT NOT NULL DEFAULT '[]',
            user_scope TEXT NOT NULL DEFAULT '公众用户',
            deployment TEXT NOT NULL DEFAULT '境内公有云',
            jurisdiction TEXT NOT NULL DEFAULT '中国',
            status TEXT NOT NULL DEFAULT '草稿',
            report_md TEXT NOT NULL DEFAULT '',
            risk_register_md TEXT NOT NULL DEFAULT '',
            checklist_md TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            project_id TEXT NOT NULL,
            doc_type TEXT NOT NULL,
            title TEXT NOT NULL,
            content_md TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE chats (
            id TEXT PRIMARY KEY,
            title TEXT NOT NULL DEFAULT '新会话',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            chat_id TEXT NOT NULL,
            role TEXT NOT NULL,
            content TEXT NOT NULL,
            meta TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        """
    )
    conn.execute(
        "INSERT INTO projects (id, name, description, app_type, data_types, user_scope, deployment, jurisdiction, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            "p1",
            "旧项目",
            "",
            "对话式AI",
            '["敏感个人信息"]',
            "公众用户",
            "境内公有云",
            "中国",
            "草稿",
            "2026-08-01T00:00:00+00:00",
            "2026-08-01T00:00:00+00:00",
        ),
    )
    conn.execute(
        "INSERT INTO documents (project_id, doc_type, title, content_md, created_at) VALUES (?, ?, ?, ?, ?)",
        ("p1", "privacy-policy", "隐私政策", "# 隐私政策", "2026-08-01T00:00:00+00:00"),
    )
    conn.execute(
        "INSERT INTO chats (id, title, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("c1", "旧会话", "2026-08-01T00:00:00+00:00", "2026-08-01T00:00:00+00:00"),
    )
    conn.execute(
        "INSERT INTO messages (chat_id, role, content, meta, created_at) VALUES (?, ?, ?, ?, ?)",
        ("c1", "user", "旧消息", '{"agent_trace": []}', "2026-08-01T00:00:00+00:00"),
    )
    conn.commit()
    conn.close()


def _run_migration(source, target, extra=()):
    env = os.environ.copy()
    env["MY_LEGAL_JWT_SECRET"] = "migration-test-secret-0123456789abcdef0123456789abcdef"
    env["PYTHONIOENCODING"] = "utf-8"
    result = subprocess.run(
        [
            sys.executable,
            "scripts/migrate_sqlite_to_postgres.py",
            "--source",
            str(source),
            "--target",
            target,
            *extra,
        ],
        cwd=str(ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    assert result.returncode == 0, result.stderr
    return result.stdout


def test_sqlite_to_sqlite_migration_keeps_chats_only(tmp_path):
    source = tmp_path / "old.db"
    target = tmp_path / "new.db"
    _create_old_db(source)

    output = _run_migration(source, f"sqlite:///{target.as_posix()}", ("--replace",))
    assert "迁移完成" in output
    assert "项目落地" in output

    engine = create_engine(f"sqlite:///{target.as_posix()}")
    with engine.connect() as conn:
        assert conn.execute(select(func.count()).select_from(chats)).scalar() == 1
        assert conn.execute(select(func.count()).select_from(messages)).scalar() == 1
    table_names = inspect(engine).get_table_names()
    assert "projects" not in table_names
    assert "documents" not in table_names


def test_migration_can_assign_chats_to_user(tmp_path):
    source = tmp_path / "old.db"
    target = tmp_path / "owned.db"
    _create_old_db(source)

    output = _run_migration(
        source,
        f"sqlite:///{target.as_posix()}",
        ("--replace", "--assign-to-phone", "13800138000"),
    )
    assert "138****8000" in output

    engine = create_engine(f"sqlite:///{target.as_posix()}")
    with engine.connect() as conn:
        chat = conn.execute(select(chats)).mappings().first()
        user = conn.execute(select(users)).mappings().first()
        assert chat["user_id"] == user["id"]
        assert chat["tenant_id"] == user["tenant_id"]
