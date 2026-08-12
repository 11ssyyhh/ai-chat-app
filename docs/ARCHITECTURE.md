# 架构说明

## 系统概览

`我的法律助手` 是一个 FastAPI + SQLAlchemy 应用：前端原生 SPA，后端提供手机号验证码认证、案件档案 CRUD、多轮问答、法规知识查询和文档生成接口。生产库使用 PostgreSQL，本地开发与测试使用 SQLite。

```mermaid
flowchart LR
    U[浏览器前端] -->|REST API + JWT| A[FastAPI]
    A --> AUTH[认证与授权]
    AUTH --> S[用户/租户]
    A --> C[案件档案]
    C --> S
    A --> O[编排 Agent]
    O --> L[中国法律专员]
    O --> P[项目落地专员]
    O --> D[文档生成专员]
    A --> DB[(PostgreSQL / SQLite)]
```

## 认证与授权

- 手机号验证码：`POST /api/auth/code` 发送 6 位验证码，开发模式返回 `debug_code`；`POST /api/auth/verify` 校验后首次自动创建用户与个人租户，并签发 JWT。
- 访客会话：`POST /api/auth/guest` 签发短时访客 token，只能访问当次会话，不能创建案件或项目。
- 资源级授权：所有案件、项目、会话查询都带当前用户/租户过滤，越权访问统一返回 404 或 403。

## 数据模型

### `tenants`

租户表，实名用户首次登录时自动创建个人租户。

### `users`

用户表，手机号唯一，`phone_hash` 用于唯一性校验与脱敏索引；对外只返回掩码手机号。

### `verification_codes`

验证码表，只存 HMAC 摘要，不存明文；包含过期时间、消费时间与错误次数。

### `cases` / `case_audits`

案件档案与审计日志。案件包含标题、Skill 类型、阶段、案情摘要 JSON、状态与操作人；每次创建、更新、归档、删除都会写入审计记录。

### `evidence_items`

证据清单项，包含名称、分类、必填标记、文件信息与状态；所有查询强制 `tenant_id + user_id`，上传文件按租户/案件/证据项分目录存放。

### `chats` / `messages`

会话与消息，支持用户与访客两种归属；消息 `meta` 保存 Agent 轨迹、引用、风险等级与关联案件。关联案件的问答会调用摘要能力合并更新 `cases.summary`，并写入 `summary_updated` 审计。

## 数据库迁移

- Schema 变更由 Alembic 管理：`python -m alembic upgrade head`。
- 旧 SQLite 数据迁移：`python scripts/migrate_sqlite_to_postgres.py --source data/my_legal_assistant.db --target "$MY_LEGAL_DATABASE_URL" [--assign-to-phone 13800138000] [--replace]`。
- 迁移脚本只迁移 chats/messages；旧版“项目落地”projects/documents 数据已按需求忽略，不再迁移。
- 已在本机 PostgreSQL 16 上验证：Alembic 建表、SQLite→PG 数据迁移、注册/建案/问答/证据全链路。

## 测试

`tests/` 使用临时 SQLite，覆盖：

- 认证：验证码发送/校验、重复手机号同一用户、访客权限、未登录拦截。
- 案件：创建、列表、详情、更新、归档、删除、审计日志。
- 租户隔离：用户 B 无法读取用户 A 的案件/会话/项目。
- 迁移：旧 SQLite 到新 SQLite 目标库的数据完整性与归属认领。
