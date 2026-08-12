# M7 团队协作与知识库：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-12 ｜ 状态：后端、测试与前端已接入

## 规划

- `docs/M5_LAW_FIRM_ROADMAP.md`：12 模块三层拆解，M7 标记为已落地。

## 已实现

### 成员与角色权限

- `GET /api/team/members`：团队成员列表，按租户隔离。
- `POST /api/team/members`：主办律师/行政可录入新成员，成员使用手机号登录同一团队空间。
- `PUT /api/team/members/{user_id}`：调整角色，角色包括主办律师、协办、助理、行政、外部专家。
- 新用户注册后自动成为所在团队的主办律师。

### 任务协同与审批流

- `GET/POST /api/team/tasks`：团队任务列表与创建，支持关联案件、指派成员、优先级、截止时间。
- `PUT/DELETE /api/team/tasks/{task_id}`：编辑与删除任务。
- `POST /api/team/tasks/{task_id}/complete|reopen`：完成任务与重新打开。
- `POST /api/team/tasks/{task_id}/approve|reject`：审批通过/驳回。
- `GET/POST /api/team/tasks/{task_id}/comments`：任务评论与 @成员提醒，评论会记录 mentions。

### 内部知识库

- `GET/POST /api/team/knowledge`：知识条目列表、检索与新建。
- `GET/PUT/DELETE /api/team/knowledge/{article_id}`：查看、编辑与删除知识条目。
- `GET /api/team/knowledge/{article_id}/versions`：版本记录，每次编辑自动保存上一版本。
- 分类支持标准模板、胜诉案例、法院口径、办案指引、案例沉淀等。

### 结案经验沉淀

- `POST /api/cases/{case_id}/knowledge/extract`：从结案报告和案件信息自动生成知识条目，胜诉案件归入“胜诉案例”，其他结果归入“案例沉淀”，并写入案件审计。

## 新增数据表 / 迁移

- 新表：`team_members`、`case_tasks`、`task_comments`、`knowledge_articles`、`knowledge_versions`。
- 迁移：`migrations/versions/0006_m7_team_knowledge.py`。

## 前端

- 顶部新增“团队协作”标签页，包含成员管理、任务协同、内部知识库三个面板。
- 案件详情新增“团队任务”面板，可添加、完成、审批、评论案件任务。
- 样式沿用现有模块中心与生命周期面板的设计体系。

## 验证

```bash
python -m pytest tests -q
node --check frontend/app.js
```

结果：`59 passed, 1 skipped`；`node --check` 通过。

## 下一步

- M8：客户档案深化、收费账单与回款、电子签章、外部数据源与办公/法院系统适配层。
