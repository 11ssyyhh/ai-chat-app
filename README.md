# 我的法律助手

面向中国个人维权场景的 AI 法律工作台：以案件档案为中心，手机号验证码登录，按“身份信任 × 案件阶段”逐步解锁能力。M1 地基、M2 证据与问答摘要、M3 技能治理与人工兜底已完成。

## 技术栈

- Python 3.12
- FastAPI + Uvicorn
- SQLAlchemy Core + Alembic
- SQLite（本地开发与测试） / PostgreSQL（生产）
- PyJWT（手机号+验证码登录、访客会话）
- pytest + FastAPI TestClient
- 原生 HTML / CSS / JavaScript 前端

## 快速启动

```bash
cd F:\gzll\my-legal-assistant
pip install -r requirements.txt
cp .env.example .env
python -m uvicorn app.main:app --reload --port 8001
```

访问：

- 工作台：http://127.0.0.1:8001/
- OpenAPI 文档：http://127.0.0.1:8001/docs
- 健康检查：http://127.0.0.1:8001/api/health

## 桌面软件模式

- 直接运行：双击 `start_desktop.bat`，或执行 `python desktop_app.py`。
  它会启动本地服务（默认 `8123` 端口）并打开应用窗口；未安装 pywebview 时
  自动改用默认浏览器打开。
- 只启动服务（测试/调试）：`python desktop_app.py --headless --port 8123`。
- 数据目录默认在项目 `data/`，可通过环境变量 `MY_LEGAL_DATA_DIR` 修改；
  数据库与上传文件都会写入该目录。
- 打包成 Windows 可执行文件：

  ```bash
  pip install -r requirements-desktop.txt
  python scripts/build_desktop.py
  ```

  产物在 `dist/ZhangWeiLegalAssistant/ZhangWeiLegalAssistant.exe`。

生产环境在 `.env` 中配置：

- `MY_LEGAL_DATABASE_URL`：PostgreSQL 连接串，例如 `postgresql+psycopg://user:pass@host:5432/my_legal`
- `MY_LEGAL_JWT_SECRET`：JWT 签名密钥
- `MY_LEGAL_OTP_DEBUG=true`：开发模式直接在接口返回验证码，生产必须关闭

密钥只写进 `.env`，不要提交到文档或代码库。

## M1 能力

- 用户/租户：每个实名手机号自动获得个人租户，案件按租户+用户隔离。
- 手机号+验证码认证：`POST /api/auth/code`、`POST /api/auth/verify`、`GET /api/auth/me`。
- 访客会话：`POST /api/auth/guest`，访客只能使用当次会话，不能创建案件。
- 案件档案：`POST/GET/PUT/DELETE /api/cases` 与 `POST /api/cases/{id}/archive`，保存案件阶段、案情摘要 JSON，并记录操作审计。
- 存量接口接入认证：chats、案件接口按当前用户/租户过滤，越权返回 404/403。
- 数据库迁移：Alembic 初始 schema + `scripts/migrate_sqlite_to_postgres.py` 数据迁移脚本。

## M2 能力（已启动）

- 证据清单：新增、列表、更新、删除、文件上传、导出编号清单。
- 多轮问答摘要回写：关联案件后，问答会自动合并更新案件摘要并写审计。
- 案件-会话关联：问答消息可绑定案件，响应返回最新 `case_summary`。
- PostgreSQL 真机验证：已在 PostgreSQL 16 上完成 Alembic 建表与 SQLite→PG 迁移验证。

## M3 能力（已接入）

- Skill 管理：租户级启用/禁用、版本与来源记录、停用技能阻止新建案件。
- 文书草稿：完整性门槛、待人工审核状态、查看/编辑/通过/驳回/删除，全部写审计。
- 流程引导：按技能生成节点清单、材料清单与时限提醒，完成节点自动推进案件阶段。
- 人工兜底：支持工单、反馈闭环与租户审计报表。

## M5 能力（律所全周期与合规底座，已接入）

- 案件全周期：案由/当事人/标的额/管辖/承办律师、接待→委托→立案→审理→判决→执行→归档、期限倒计时、里程碑、结案报告与结果统计。
- 利益冲突检测：当事人库 + 对立方角色自动拦截，人工确认后可继续。
- 证据链分析：缺失分类、时间线、证明力弱项、三性质证意见初稿。
- 文书校对：错别字、法条引用、金额格式、当事人一致性检查。
- 规划文档：`docs/M5_LAW_FIRM_ROADMAP.md`；实现摘要：`docs/M5_SUMMARY.md`。

## M6 能力（案情分析与庭审辅助，已接入）

- 案情分析与策略：事实要素抽取、风险等级、胜诉可能性预判、赔偿测算、策略路径对比、对手质证演练。
- 庭审辅助：庭审提纲、庭审小结、补充意见、判决预判、判后分析与执行方案。
- 报告留痕：`case_analysis_reports` + 案件审计，AI 初稿需人工复核。
- 规划与摘要：`docs/M5_LAW_FIRM_ROADMAP.md`、`docs/M6_SUMMARY.md`。

## M7 能力（团队协作与知识库，已接入）

- 成员管理：主办律师/协办/助理/行政/外部专家角色，按手机号加入同一团队空间。
- 任务协同：关联案件、指派成员、优先级、截止时间、完成/重开、审批通过/驳回、评论与 @提醒。
- 内部知识库：标准模板、胜诉案例、法院口径、办案指引、案例沉淀，支持检索与版本管理。
- 结案沉淀：从结案报告一键生成知识条目并写入案件审计。
- 摘要文档：`docs/M7_SUMMARY.md`。

## AI 能力补充（RAG / 流式 / 工具调用 / 评测）

- **本地 RAG 法律知识库**：`app/rag.py` 对内置法律主题、Skill manifests 与
  `data/knowledge/*.json` 建轻量 BM25 索引，问答和文书生成时自动注入检索上下文，
  回答中返回 `retrieved_sources`。检索接口：`POST /api/legal/retrieve`。
- **流式输出**：`POST /api/legal/ask/stream` 与
  `POST /api/chats/{id}/messages/stream` 返回 SSE；前端聊天默认走流式渲染，
  失败时自动回退到普通接口。
- **Function calling**：设置 `QIANWEN_LLM_TOOLS=true` 后，LLM 可调用
  `retrieve_law`、`detect_skill` 两个本地工具；未开启时自动回退到规则识别。
- **RAG 评测**：`python scripts/eval_rag.py` 使用 `data/eval_set.json` 跑
  检索 hit@k 与应用链路回答评测，输出 `data/eval_rag_results.json` 与
  `docs/EVAL_RAG_REPORT.md`；默认规则兜底模式无需 API Key，`--llm` 可切换真实模型。

新增环境变量：

```dotenv
QIANWEN_LLM_TOP_K=4
QIANWEN_LLM_TOOLS=false
```

## 多模态：视觉与听觉模块

- **视觉模块**：`app/multimodal.py` 提供图片分析（概述、OCR、对象、风险），
  基于 `qwen-vl-plus`；证据图片上传后自动写入 `AI 视觉分析` 到证据备注，
  也可通过证据列表的 `AI 分析` 按钮手动重跑。
- **听觉模块**：音频证据上传后自动转写（`qwen-audio-turbo` 等 OpenAI 兼容
  ASR），写入 `AI 语音转写` 备注；聊天输入框支持上传音频转写后作为文字提问。
- **语音对话**：聊天区支持麦克风录音（点击录音按钮，转写后自动发送），
  并支持「语音回复」开关：开启后助手回答完成会自动朗读；服务器 TTS 不可用时
  自动回退到浏览器 SpeechSynthesis。麦克风录音需要 localhost 或 HTTPS，
  并允许浏览器麦克风权限。
- **语音合成（可选）**：设置 `QIANWEN_TTS_ENABLED=true` 后，助手回答旁会出现
  播放按钮，通过 `POST /api/multimodal/tts` 生成语音。
- 独立接口：
  - `GET /api/multimodal/status`
  - `POST /api/multimodal/vision/analyze`
  - `POST /api/multimodal/audio/transcribe`
  - `POST /api/multimodal/tts`

## 迁移到 PostgreSQL

先创建目标库并配置 `MY_LEGAL_DATABASE_URL`，然后：

```bash
python -m alembic upgrade head
python scripts/migrate_sqlite_to_postgres.py --source data/my_legal_assistant.db \
    --target "$MY_LEGAL_DATABASE_URL" --assign-to-phone 13800138000 --replace
```

`--assign-to-phone` 会把旧会话归属到指定手机号；旧版“项目落地”的 projects/documents 数据已按需求忽略，不再迁移。

本机没有 PostgreSQL 时，可一键启动嵌入式本地实例：

```bash
python scripts/start_local_postgres.py --port 5433 --db my_legal
```

## 测试

```bash
python -m pytest tests -q
```

测试使用临时 SQLite 数据库，覆盖认证、案件 CRUD、租户隔离、迁移脚本和原有问答/项目链路。

## 目录结构

```text
my-legal-assistant/
├── app/
│   ├── main.py
│   ├── api.py                # 会话、项目、文档接口
│   ├── auth.py               # 手机号+验证码认证接口
│   ├── cases.py              # 案件档案接口
│   ├── security.py           # JWT、验证码、鉴权依赖
│   ├── storage.py            # SQLAlchemy 数据访问与 schema
│   ├── legal_api.py          # Phase 0 法律问答原型接口
│   ├── agents/
│   └── skills/
├── frontend/
├── migrations/               # Alembic
├── scripts/
│   └── migrate_sqlite_to_postgres.py
├── tests/
├── docs/
└── requirements.txt
```

## 法律边界

系统输出基于内置法规主题和规则引擎，用于流程参考，不构成正式法律意见。涉及备案、申报、处罚责任、具体合同或重大合规判断时，应由执业律师复核。
