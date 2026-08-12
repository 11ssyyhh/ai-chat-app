# M1 地基层：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-11 ｜ 状态：代码与测试完成，待 PostgreSQL 真机验证

## 完成内容

- 用户/租户模型：`tenants`、`users`，手机号唯一，个人租户自动创建。
- 手机号+验证码认证：验证码 HMAC 摘要存储、过期/错误次数限制、JWT 登录态。
- 访客会话：短时 token，仅当次会话可用，不能建案。
- 案件档案 CRUD：创建、列表、详情、更新、归档、删除；每次操作写 `case_audits`。
- 存量接口接入认证：chats、案件接口按当前用户/租户过滤。
- 数据层迁移：SQLAlchemy Core + Alembic；`scripts/migrate_sqlite_to_postgres.py` 从 SQLite 迁移到 PostgreSQL（旧版 projects/documents 已按需求忽略）。
- 前端最小接入：登录/注册/访客入口、案件列表/新建/保存/再打开/归档。

## 新增接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/auth/code` | 发送手机号验证码（开发模式返回 `debug_code`） |
| POST | `/api/auth/verify` | 校验并注册/登录，返回 JWT |
| GET | `/api/auth/me` | 当前实名用户信息 |
| POST | `/api/auth/guest` | 创建访客会话 |
| POST | `/api/cases` | 创建案件 |
| GET | `/api/cases` | 我的案件列表 |
| GET | `/api/cases/{id}` | 案件详情（含审计） |
| PUT | `/api/cases/{id}` | 更新案件 |
| POST | `/api/cases/{id}/archive` | 归档案件 |
| DELETE | `/api/cases/{id}` | 删除案件 |

## 验证结果

```bash
python -m pytest tests -q
```

结果：`23 passed`，覆盖认证、案件、租户隔离与迁移脚本。另通过 API 冒烟验证“注册 → 建案 → 列表 → 再打开 → 访客拒绝”链路。

## 环境配置

- `.env.example` 已加入 `MY_LEGAL_DATABASE_URL`、`MY_LEGAL_JWT_SECRET`、`MY_LEGAL_OTP_DEBUG` 等占位项。
- 实际密钥只写 `.env`，不进入文档或提交。

## 下一步（M2）

- 多轮案情问答与案情结构化抽取
- 证据清单上传/预览/删除/分类
- 文件上传安全校验与对象存储
- 案件-会话-证据关联
