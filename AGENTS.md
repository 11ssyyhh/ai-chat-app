# 项目级指令（我的法律助手）

## 默认执行 Agent

- 新对话默认调用 Codex 默认 Agent 继续本项目，除非任务明确需要专项 Agent 或专项 Skill。
- 开始前先读 `docs/HANDOFF.md`，再按当前里程碑执行。
- 涉及前端视觉、体验或页面美化时，使用 `ui-ux-pro-max` Skill，并先读 `design-system/default/MASTER.md`。
- 不主动展示 Agent 全清单；用户要求查看时才展示。

## 项目边界

- 沿用 `app/` 的 FastAPI + SQLAlchemy 结构与 `frontend/` 原生前端。
- 不删除或重构现有功能。
- API 密钥只写入 `.env`，禁止写入文档或提交。
- 修改前端后运行 `node --check frontend/app.js`，并跑 `python -m pytest tests -q`。
