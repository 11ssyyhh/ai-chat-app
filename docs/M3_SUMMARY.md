# M3 治理与兜底：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-11 ｜ 状态：代码、测试与前端已接入

## 已完成

### Skill 管理

- `skills` 表从 `app/skills/manifests/*.json` 启动时自动播种，记录 `version`、`source`、`manifest` 与全局启用状态。
- `tenant_skill_settings` 支持租户级启用/禁用，`skill_audits` 记录每次开关与版本变更。
- `GET /api/skills` 返回技能状态、版本、来源与完整 manifest；`PUT /api/skills/{skill_id}` 切换租户启用状态。
- 案件创建/修改会拒绝使用已停用技能，不同租户互不影响。

### 文书草稿生成

- `POST /api/cases/{case_id}/documents` 按 manifest 必填字段执行完整性门槛，缺失时返回 `422 + completeness`。
- 通过门槛后调用 `legal_llm.generate_document` 生成草稿，初始状态固定为 `pending_review`，记录来源、风险、引用与未核验引用。
- `GET/PUT/DELETE /api/cases/{case_id}/documents[/{document_id}]` 支持列表、查看、编辑与删除；编辑会重新回到待审核状态。
- `POST /api/cases/{case_id}/documents/{document_id}/review` 支持 `approved/rejected`，驳回必须填写审核意见，并写入 `document_audits` 与案件审计。

### 流程引导

- 五类技能内置流程模板：情况梳理、证据固定、书面沟通、法律程序、人工复核。
- `GET /api/cases/{case_id}/progress` 自动播种节点，返回进度百分比、材料清单与时限提醒。
- `POST /api/cases/{case_id}/progress/{node_id}/complete|skip|reopen` 推进节点；完成节点会自动同步案件阶段并写审计。
- 时限提醒区分 `upcoming / urgent / overdue`。

### 人工兜底与审计报表

- `POST/GET/PUT /api/support/tickets` 提供人工工单闭环；关联案件时写入案件审计。
- `POST/GET /api/feedback` 提供反馈闭环，校验评分与对象类型。
- `GET /api/audit/report` 聚合案件、文书、工单、反馈、技能变更与审计动作统计。

## 新增接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/api/skills` | 技能列表（含租户启用状态） |
| PUT | `/api/skills/{skill_id}` | 租户级启用/禁用 |
| POST | `/api/cases/{case_id}/documents` | 生成待审核文书草稿 |
| GET/PUT/DELETE | `/api/cases/{case_id}/documents[/{id}]` | 文书草稿管理 |
| POST | `/api/cases/{case_id}/documents/{id}/review` | 人工审核通过/驳回 |
| GET | `/api/cases/{case_id}/progress` | 流程节点与提醒 |
| POST | `/api/cases/{case_id}/progress/{node_id}/complete|skip|reopen` | 节点推进 |
| POST/GET/PUT | `/api/support/tickets[/{id}]` | 人工工单 |
| POST/GET | `/api/feedback` | 反馈闭环 |
| GET | `/api/audit/report` | 审计报表 |

## 数据模型

新增表：`skills`、`tenant_skill_settings`、`skill_audits`、`document_drafts`、`document_audits`、`case_process_nodes`、`support_tickets`、`feedback_items`。

迁移：`migrations/versions/0002_m3_governance.py`，已在本机 SQLite 执行 `alembic upgrade head` 验证。

## 前端

- 新增“服务中心”页：技能开关、人工工单、反馈表单与审计报表。
- 案件详情新增“流程引导”与“文书草稿”面板：动态必填字段、完整性提示、草稿查看/编辑/通过/驳回/删除。
- 案件类型下拉只展示当前租户已启用技能。

## 验证

```bash
python -m pytest tests -q
```

结果：`42 passed, 1 skipped`。

PostgreSQL 集成测试：

```bash
$env:MY_LEGAL_PG_TEST_URL="postgresql+psycopg://postgres@127.0.0.1:5433/my_legal"
python -m pytest tests/test_postgres_integration.py -q -s
```

结果：`1 passed`，覆盖技能开关、文书生成与审核、流程推进、工单与反馈。

预览服务：`http://127.0.0.1:8001`，已重启加载新代码。

## 下一步

- M4：限流、CORS/安全头、结构化日志、密钥托管与生产部署。
- 外部合规：短信服务商、文件病毒扫描、模型供应商报价单与数据处理协议。
- 律师书面意见与合规检查清单回填。
