# M5 律所全周期与合规底座：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-12 ｜ 状态：后端、测试、前端与迁移已完成

## 规划

- `docs/M5_LAW_FIRM_ROADMAP.md`：12 模块三层拆解（MVP 优先 / 第三方数据源 / 私有化部署），并给出 M6-M8 后续批次。

## 已实现

### 案件全周期管理（模块 1）

- 案件档案新增：案由、标的额、管辖、承办律师、生命周期阶段。
- 生命周期：接待 → 委托 → 立案 → 审理 → 判决 → 执行 → 归档，支持逐级推进并写审计。
- 期限管理：举证期限、上诉期限、诉讼时效、续封期限、其他；带倒计时与 overdue/urgent/upcoming 状态，可完成/删除。
- 里程碑：开庭、调解、续期、续费、结案、其他；可完成/删除并生成提醒。
- 待办聚合：从未完成期限与里程碑自动生成任务清单。
- 结案管理：结案报告、归档检查清单、结果（胜诉/败诉/调解/撤诉/执行中/其他）；结案自动进入归档并统计。

### 利益冲突检测（模块 10 / 7）

- 当事人库：原告/被告/申请人/被申请人/第三人/其他，按租户隔离。
- 新增当事人时自动比对对立方角色；命中冲突默认 409 拦截，人工确认后可继续。
- 独立冲突预检接口：`POST /api/cases/{case_id}/conflict-check`。

### 证据链分析（模块 4）

- `POST /api/cases/{case_id}/evidence/analysis`：
  - 按案件类型检查缺失证据分类；
  - 生成证据时间线；
  - 输出证明力弱项；
  - 生成真实性/合法性/关联性三性质证意见初稿（规则引擎，需律师复核）。

### 文书校对（模块 3）

- `POST /api/cases/{case_id}/documents/{document_id}/proofread`：
  - 常见错别字；
  - 占位符与待补充信息；
  - 括号配对；
  - 金额分隔格式；
  - 法条引用白名单与 [未核验] 标记；
  - 当事人名称与诉讼角色一致性提示。
- 校对结果写入文书与案件审计。

## 新增数据表 / 字段

- `cases` 新增：`lifecycle_stage`、`cause`、`amount`、`jurisdiction`、`assigned_lawyer`。
- 新表：`case_parties`、`case_deadlines`、`case_milestones`、`case_closures`。
- 迁移：`migrations/versions/0003_m5_case_lifecycle.py`，本地 SQLite 已执行 `alembic upgrade head`。

## 新增接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET/PUT | `/api/cases/{id}/lifecycle` | 生命周期与档案 |
| POST | `/api/cases/{id}/lifecycle/advance` | 推进阶段 |
| GET/POST | `/api/cases/{id}/parties` | 当事人列表/新增（含冲突拦截） |
| PUT/DELETE | `/api/cases/{id}/parties/{party_id}` | 修改/删除当事人 |
| POST | `/api/cases/{id}/conflict-check` | 冲突预检 |
| POST | `/api/cases/{id}/deadlines` | 新增期限 |
| PUT/DELETE | `/api/cases/{id}/deadlines/{deadline_id}` | 修改/删除期限 |
| POST | `/api/cases/{id}/deadlines/{deadline_id}/complete` | 完成期限 |
| POST | `/api/cases/{id}/milestones` | 新增里程碑 |
| PUT/DELETE | `/api/cases/{id}/milestones/{milestone_id}` | 修改/删除里程碑 |
| POST | `/api/cases/{id}/milestones/{milestone_id}/complete` | 完成里程碑 |
| POST | `/api/cases/{id}/closure` | 结案归档 |
| GET | `/api/cases/lifecycle-stats` | 阶段/结案结果统计 |
| POST | `/api/cases/{id}/evidence/analysis` | 证据链分析 |
| POST | `/api/cases/{id}/documents/{doc_id}/proofread` | 文书校对 |

## 前端

- 案件详情新增“案件全周期”面板：阶段进度条、档案表单、当事人、期限、里程碑、结案归档、待办提醒。
- 证据面板新增“证据链分析”入口。
- 文书编辑新增“校对”入口。
- 新增“模块中心”视图：客户档案、法规检索、研究备忘、计时计费与全所数据总览，支持新增、删除与检索。
- 样式沿用 `design-system/default/MASTER.md` 与 ui-ux-pro-max 规则。

## 验证

```bash
python -m pytest tests -q
node --check frontend/app.js
```

结果：`50 passed, 1 skipped`；`node --check` 通过。

运行中的服务已加载新路由：`http://127.0.0.1:8001`。

## 下一步

- M6：庭审提纲、案情要素抽取、赔偿测算、策略路径对比、判后分析。
- M7：角色权限、任务协同、内部知识库、结案经验沉淀。
- M8：客户档案、财务台账、电子签章、外部数据源与办公/法院系统适配层。
