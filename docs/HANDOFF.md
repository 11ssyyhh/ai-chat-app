> **M7+ 更新（2026-08-12）**：团队成员升级为 AI 智能客服，支持自然语言命令、多角色自动分工协作、任务与知识库写回，见 [M7_SUMMARY.md](M7_SUMMARY.md)。

> **M1 更新（2026-08-11）**：M1 地基层代码与测试已完成，见 [M1_SUMMARY.md](M1_SUMMARY.md)。
> **M2 更新（2026-08-11）**：证据清单与问答摘要回写已实现，PostgreSQL 16 真机验证通过，见 [M2_SUMMARY.md](M2_SUMMARY.md) 与 [COMMERCIAL_READINESS.md](COMMERCIAL_READINESS.md)。
> **M3 更新（2026-08-11）**：技能管理、文书草稿审核、流程引导与人工兜底已实现，见 [M3_SUMMARY.md](M3_SUMMARY.md)。
> **M4 前序更新（2026-08-12）**：已验证码登录修复、智能问答链路恢复；前端按 `ui-ux-pro-max` 完成法律合规美化，设计基线见 `design-system/default/MASTER.md`。
> **M5 更新（2026-08-12）**：12 模块律所全周期规划与首批功能已落地，见 [M5_LAW_FIRM_ROADMAP.md](M5_LAW_FIRM_ROADMAP.md) 与 [M5_SUMMARY.md](M5_SUMMARY.md)。新增案件全周期管理、期限/里程碑、结案统计、利益冲突检测、证据链分析、文书校对；迁移 `0003_m5_case_lifecycle` 已执行。
> **M6 更新（2026-08-12）**：案情分析与庭审辅助已落地，见 [M6_SUMMARY.md](M6_SUMMARY.md)。新增策略分析、胜诉预判、庭审提纲/小结、判后分析、对手质证演练，并写入 `case_analysis_reports`；迁移 `0005_m6_case_analysis` 已执行。
> **模块中心修复（2026-08-12）**：补齐“模块中心”前端视图，展示客户档案、法律检索、研究备忘、计时计费与全所数据总览，并支持新增、删除与检索操作。
> **M7 更新（2026-08-12）**：团队协作与知识库已落地，见 [M7_SUMMARY.md](M7_SUMMARY.md)。新增成员角色、任务协同与审批、评论与 @提醒、知识库版本管理、结案经验沉淀；迁移 `0006_m7_team_knowledge` 已执行。

# 项目交接说明（给下一个对话）

> 版本：v0.2 ｜ 日期：2026-08-12
>
> 用途：让新开一个 Codex 对话也能完整接上当前进度。新对话先读本文档列出的材料，再按"下一步选项"执行。
>
> **调用约定**：下一个新对话默认调用 Codex 默认 Agent 继续本项目；涉及前端视觉、体验或页面美化时，按项目 `AGENTS.md` 使用 `ui-ux-pro-max` Skill，并先读 `design-system/default/MASTER.md`。

## 1. 当前状态

"可成长的 AI 法律助手"正式产品规划已进入阶段 0 收口：

- 完整需求：933 条勾选项（PRODUCT_REQUIREMENTS.md）
- 模型：DeepSeek flash/pro、qwen-flash/plus 已实测，100 用例全量评测完成
- 法条白名单与运行时校验已接入
- 原型最小链路已跑通：多轮问答 → 案情摘要 → 文书初稿
- 5 个官方 Skill manifest 已生成
- 阶段 0 评审决策书已备好，等待产品委员会表决

代码侧可继续推进；外部待办需要人去完成。

## 2. 先读这些文档（按顺序）

1. [HANDOFF.md](HANDOFF.md) — 本交接说明
2. [M1_SUMMARY.md](M1_SUMMARY.md) — M1 用户/租户、认证、案件档案
3. [M2_SUMMARY.md](M2_SUMMARY.md) — M2 证据清单、问答摘要回写
4. [M3_SUMMARY.md](M3_SUMMARY.md) — M3 技能管理、文书审核、流程引导、人工兜底
5. [COMMERCIAL_READINESS.md](COMMERCIAL_READINESS.md) — 商用就绪度检查表
6. [ARCHITECTURE.md](ARCHITECTURE.md) — 系统架构与数据模型
7. [M6_SUMMARY.md](M6_SUMMARY.md) — M6 案情分析与庭审辅助
8. [M7_SUMMARY.md](M7_SUMMARY.md) — M7 团队协作与知识库

关键代码与数据：

- 原型接口：`app/legal_llm.py`、`app/legal_api.py`、`app/citation_validate.py`
- Skill manifest：`app/skills/manifests/*.json`
- 前端设计基线：`design-system/default/MASTER.md`
- 后端存储：`app/storage.py`、`app/auth.py`、`app/cases.py`、`app/evidence.py`
- 前端：`frontend/index.html`、`frontend/styles.css`、`frontend/app.js`

## 3. 下一步选项（按优先级）

**A. M4 生产安全与合规（推荐，不依赖外部）**

- 限流、CORS/安全头、结构化日志、密钥托管
- 文件病毒扫描与对象存储抽象
- 短信服务商接入（替换开发调试码）

**B. 收口剩余外部依赖**

- 向阿里云/DeepSeek 索要官方报价单与数据处理协议
- 委托律师出具书面意见（用 PHASE0_LAWYER_ENGAGEMENT.md）
- 召开阶段 0 评审会并表决 PHASE0_REVIEW_DECISION.md 三个决策点

**C. 继续扩充评测与供应商**

- 智谱 GLM、豆包/火山方舟 POC
- 每 Skill 评测集扩到更大量级、接入人工/LLM 裁判复核

**D. 后续商业化**

- Skill 市场、律师认证共建、四层定价（免费/专业/律师/企业）
- 正式产品按"身份信任 × 案件阶段"解锁能力

## 4. 环境与常用命令

- 工作目录：`F:\gzll\my-legal-assistant`
- 测试：`python -m pytest tests -q`
- 启动：`python -m uvicorn app.main:app --reload --port 8001`
- 链路冒烟：`python scripts/smoke_legal_chain.py`
- 评测复跑：`python scripts/run_eval.py` + `python scripts/score_eval.py`
- API 密钥只在 `.env`（已 gitignore）：DeepSeek 用 `MY_LEGAL_LLM_*`，千问用 `QIANWEN_LLM_*`；不要写入文档或提交

## 5. 可直接复制给下一个对话的提示词

```text
请以 Codex 默认 Agent 继续推进 F:\gzll\my-legal-assistant 的"可成长的 AI 法律助手"项目。

先读：
1. AGENTS.md（项目级调用约定）
2. docs/HANDOFF.md（当前交接）
3. docs/M1_SUMMARY.md
4. docs/M2_SUMMARY.md
5. docs/M3_SUMMARY.md
6. docs/COMMERCIAL_READINESS.md

当前已完成：M1 用户/租户与认证、M2 证据与问答摘要、M3 技能/文书/流程/人工兜底；
验证码登录与智能问答已修复；前端已按 ui-ux-pro-max 完成法律合规美化。

下一步：按 docs/COMMERCIAL_READINESS.md 执行 M4 生产安全与合规；
涉及前端时使用 ui-ux-pro-max 并读取 design-system/default/MASTER.md。

注意：API 密钥只在 .env，不要写入文档或提交；测试用 python -m pytest tests -q；
前端改动后运行 node --check frontend/app.js。
```

> 新对话只需把上面提示词贴进去即可；如果只想继续当前线程，直接在本任务里说"继续"。
