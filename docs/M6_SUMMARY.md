# M6 案情分析与庭审辅助：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-12 ｜ 状态：后端、测试与前端已接入

## 规划

- `docs/M5_LAW_FIRM_ROADMAP.md`：12 模块三层拆解（MVP 优先 / 第三方数据源 / 私有化部署），M6 标记为已落地。

## 已实现

### 案情分析与策略（模块 5）

- `POST /api/cases/{case_id}/analysis/strategy`：生成并保存策略分析报告，包含事实要素、风险等级、胜诉可能性预判、请求权基础、举证责任、抗辩点、赔偿测算、路径对比与对手预判。
- `POST /api/cases/{case_id}/analysis/opponent`：模拟对方律师质证，生成对方主张、证据弱点、反驳要点与庭前准备清单。
- 胜诉可能性预判按案由、证据完整性、风险等级给出参考区间，并注明不构成结果承诺。

### 庭审辅助（模块 6）

- `POST /api/cases/{case_id}/analysis/hearing-outline`：生成庭审提纲，包括发问提纲、质证提纲、辩论要点与庭前检查清单。
- `POST /api/cases/{case_id}/analysis/hearing-summary`：保存庭审小结、争议焦点、补充意见与判决预判。
- `POST /api/cases/{case_id}/analysis/post-judgment`：保存判后分析，按裁判结果生成上诉可行性评估与执行方案建议。

### 报告留存与审计

- `GET /api/cases/{case_id}/analysis`：按时间倒序列出该案件全部分析报告。
- `GET /api/cases/{case_id}/analysis/{report_id}`：查看单份报告。
- 每次生成或保存都会写入 `case_analysis_reports` 与 `case_audits`，保留 AI 初稿、来源与人工复核标记。

## 新增数据表 / 迁移

- 新表：`case_analysis_reports`。
- 迁移：`migrations/versions/0005_m6_case_analysis.py`。

## 新增接口

| 方法 | 路径 | 说明 |
|---|---|---|
| POST | `/api/cases/{case_id}/analysis/strategy` | 生成并保存策略分析 |
| POST | `/api/cases/{case_id}/analysis/hearing-outline` | 生成并保存庭审提纲 |
| POST | `/api/cases/{case_id}/analysis/hearing-summary` | 保存庭审小结 |
| POST | `/api/cases/{case_id}/analysis/post-judgment` | 保存判后分析 |
| POST | `/api/cases/{case_id}/analysis/opponent` | 模拟对方质证 |
| GET | `/api/cases/{case_id}/analysis` | 分析报告列表 |
| GET | `/api/cases/{case_id}/analysis/{report_id}` | 单份分析报告 |

## 前端

- 案件详情新增“案情分析与庭审辅助”面板。
- 一键生成策略分析、庭审提纲、对手质证；提供庭审小结与判后分析表单。
- 报告按时间倒序展示，可展开查看结构化内容。
- 样式沿用 `design-system/default/MASTER.md` 与现有生命周期面板。

## 验证

```bash
python -m pytest tests -q
node --check frontend/app.js
```

结果：`54 passed, 1 skipped`；`node --check` 通过。

## 下一步

- M7：角色权限、任务协同、内部知识库、结案经验沉淀。
- M8：客户档案、收费与账单、电子签章、外部数据源与办公/法院系统适配层。
