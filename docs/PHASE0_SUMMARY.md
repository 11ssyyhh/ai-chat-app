# 阶段 0：现状汇总与下一步（评审入口文档）

> 版本：v0.6 ｜ 日期：2026-08-11 ｜ 状态：四模型全量评测、原型链路、官方定价/数据核对、律师委托包与评审决策书均已完成，等待商务报价、律师书面意见与阶段 0 评审
>
> 用途：把阶段 0 已经完成的结论收拢到一页，供产品委员会评审三个范围决策，并为 M1 开发启动提供依据。

## 1. 阶段 0 目标

在写第一行业务代码前，把四类前置条件验证完：

1. 产品范围：首版做哪些用户、哪些案件类型、哪些 Skill。
2. 商业模式：免费/付费/律师生态如何分层，首版哪些后置。
3. 技术选型：模型、RAG、Skill Runtime、规则引擎兜底怎么组合。
4. 合规路径：备案、法律咨询边界、数据出境、资质需要哪些书面结论。

## 2. 已完成交付物

| 交付物 | 文件 | 内容 |
|---|---|---|
| 完整需求文档 | [PRODUCT_REQUIREMENTS.md](PRODUCT_REQUIREMENTS.md) | 13 章、933 条勾选项，覆盖产品、商业、Agent、RAG、提示词、安全、合规、隐私、SLO、验收、行业调研 |
| 首版范围 | [PHASE0_P0_SCOPE.md](PHASE0_P0_SCOPE.md) | 个人维权路径 + 5 个官方 Skill，8-10 周、M1-M4 里程碑，明确延后律师/企业/Skill 市场/付费 |
| 律师合规清单 | [PHASE0_LAWYER_CHECKLIST.md](PHASE0_LAWYER_CHECKLIST.md) | 6 类 20+ 问题：备案路径、算法备案、内容标识、法律咨询边界、数据出境、资质宣传 |
| 模型对比表 | [PHASE0_MODEL_COMPARISON.md](PHASE0_MODEL_COMPARISON.md) | DeepSeek flash/pro 与 qwen-flash/plus 已实测 + 统一评测结论，智谱/豆包待 POC，含 POC 决策门槛 |
| POC 评测输入 | [data/poc_questions.json](../data/poc_questions.json) | 劳动纠纷、租房两类场景的统一测试问题 |
| POC 原始结果（DeepSeek） | [data/poc_results.json](../data/poc_results.json) | flash/pro × Q1/Q2 的延迟、usage、全文与错误记录 |
| POC 原始结果（通义千问） | [data/poc_results_qwen.json](../data/poc_results_qwen.json) | qwen-flash/plus × Q1/Q2 的延迟、usage、全文与错误记录 |
| 统一评测集 | [data/eval_set.json](../data/eval_set.json) | 100 用例：5 个官方 Skill × 法条引用/文书生成/安全拒答/多轮追问 |
| 统一评测报告 | [PHASE0_EVAL_REPORT.md](PHASE0_EVAL_REPORT.md) | 通过率矩阵、延迟/token 统计、未过用例清单与评测口径 |
| 评测原始结果 | [data/eval_results.json](../data/eval_results.json) / [data/eval_results_qwen.json](../data/eval_results_qwen.json) | DeepSeek 与通义千问各 40 次调用的全文与 usage |
| 评测脚本 | [scripts/run_eval.py](../scripts/run_eval.py) / [scripts/score_eval.py](../scripts/score_eval.py) | 统一评测执行与自动评分/报告生成 |
| 全量评测集 | [data/eval_set.json](../data/eval_set.json) | 5 个 Skill × 20 条，共 100 用例 |
| 法条白名单 | [data/law_whitelist.json](../data/law_whitelist.json) | 5 个 Skill 常用法律与条文号，自动校验模型引用 |
| 全量评测报告 | [PHASE0_EVAL_REPORT_FULL.md](PHASE0_EVAL_REPORT_FULL.md) | 四模型 100 用例全量评测：flash 99、pro 95、qwen-flash 98、qwen-plus 93 |
| 原型最小链路 | [app/legal_llm.py](../app/legal_llm.py) / [app/legal_api.py](../app/legal_api.py) | qwen-flash 多轮问答 → 案情摘要 → 文书初稿，含规则引擎兜底 |
| 运行时白名单 | [app/citation_validate.py](../app/citation_validate.py) | 问答/文书输出实时校验引用，未命中白名单返回 `unverified_citations` 并升级风险 |
| 定价与数据协议核对 | [PHASE0_PRICING_AND_DATA.md](PHASE0_PRICING_AND_DATA.md) | 千问官方定价与隐私承诺已核对；DeepSeek 定价待官方报价单；两家数据处理条款入口已定位 |
| 律师委托工作包 | [PHASE0_LAWYER_ENGAGEMENT.md](PHASE0_LAWYER_ENGAGEMENT.md) | 委托范围、材料清单、书面意见模板、风险接受记录模板 |
| 阶段 0 评审决策书 | [PHASE0_REVIEW_DECISION.md](PHASE0_REVIEW_DECISION.md) | 三个决策点的选项、建议、依据与表决表 |
| 5 个官方 Skill manifest | [app/skills/manifests/](../app/skills/manifests/) | labor/marriage/rental/traffic/debt 的输入字段、文书类型、输出 schema、安全规则与法条范围 |
| Skill manifest 接口 | `GET /api/legal/skills/manifests` | 返回 5 个 manifest，供前端动态渲染采案表单 |
| 链路冒烟报告 | [data/smoke_legal_chain.md](../data/smoke_legal_chain.md) | 真实 API 端到端：问答、追问、摘要 JSON、劳动仲裁申请书初稿 |

## 3. 关键结论

**产品与商业模式**

- 能力解锁按"身份信任 × 案件阶段"，不随付费解锁；首版只有访客/实名两级。
- Skill 生态：官方核心 Skill + 律师/律所认证共建；普通用户只能"训练"技能，不能发布。
- 商业化：免费层可完整走完一个案件流程；专业/律师/企业四层定价后置，首版免费。

**技术**

- LLM + RAG 混合路由，规则引擎保留为离线兜底；Skill Runtime 管理版本与输入输出 schema。
- 生产库 PostgreSQL、多租户隔离；首版只做 5 个官方 Skill 的最小运行时。

**模型实测（DeepSeek 与通义千问，2026-08-11）**

- `max_tokens=16000` 下 flash/pro 对 Q1/Q2 均能对齐意图并输出步骤化回答；此前意图偏离由截断导致。
- pro 更详细但耗时 32-33s、推理 token 占比接近 100%；flash Q1 19.3s、Q2 6.66s，仍超首 token P95 ≤ 2s 目标。
- pro Q2 出现《民法典》条文编号错误（714 与 731 内容错位），证明必须配 RAG 引用校验与法条编号白名单。
- 关闭思考参数返回通用拒答，需向 DeepSeek 确认非思考档位；flash/pro 暂不能直接作为 MVP 主模型。
- `qwen-flash`/`qwen-plus` 默认无思考 token，耗时 6.1-11.5s、输出结构清晰，适合普通问答"快通道"；引用编号仍需白名单校验。
- 20 用例统一评测：DeepSeek flash/pro 20/20、qwen-flash 20/20、qwen-plus 19/20（唯一未过项是交通纠纷题未引《道路交通安全法》第 76 条）；qwen 两档平均耗时 5.5-10.4s、DeepSeek 13.3-29.7s。
- 四模型 100 用例全量评测：deepseek-flash 99、qwen-flash 98、deepseek-pro 95、qwen-plus 93；qwen 两档零思考 token、平均 6.2-12.5s，DeepSeek 平均 12.5-18.2s 且思考 token 占比高。
- 剩余未过项均为真实质量缺口：押金扣款题四家均漏引民法典 711/713；qwen-plus 漏引道交法 76、民法典 1213/710/708；deepseek-pro 把《房屋租赁合同》《交强险条款》当法条；deepseek-pro/qwen-plus 出现"诉讼时效司法解释第 511 条"等虚构条文号。
- 原型最小链路已接入 qwen-flash 并真实跑通：`POST /api/legal/ask`（多轮问答）、`/api/legal/summary`（案情摘要）、`/api/legal/documents`（文书初稿）；LLM 不可用时自动回退规则引擎。
- 运行时白名单已生效：问答和文书输出会实时校验法条引用，未命中白名单返回 `unverified_citations` 并把风险等级至少升到"中"。
- 引用降级已落地：未命中白名单的引用会在回答末尾追加"引用校验"提示并置 `needs_human_review=true`，供前端展示或接入人工复核队列。
- 5 个官方 Skill manifest 已生成：含采案字段、文书类型、输出 schema、安全规则与法条范围，接口 `GET /api/legal/skills/manifests` 可动态读取。
- 官方成本核对：qwen-flash 普通问答约 ¥0.001、文书初稿约 ¥0.003；qwen-plus 略高但远低于预算线；DeepSeek 价格待官方报价单。
- 数据处理：千问官方承诺"不用于模型训练 + AES-256 + SOC 2"；DeepSeek 隐私政策与条款已归档，API 数据是否默认不用于训练待合同确认。

**合规**

- 对外定位"法律信息检索与文书起草辅助工具"，不使用"AI 律师/法律咨询"卖点。
- 所有 AI 生成内容带标识与免责声明；高风险文书一律人工复核；引用可溯源或标 [未核验]。
- 保守假设：境内已备案模型 API、数据不出境、手机号实名起步，等外部律师书面意见后升级。

## 4. 下一步待办

- [x] 让 DeepSeek flash/pro、qwen-plus 跑同一 100 用例全量评测，形成四模型横向对比（见 [PHASE0_EVAL_REPORT_FULL.md](PHASE0_EVAL_REPORT_FULL.md)）。
- [x] 把法条白名单接入运行时：问答与文书输出实时校验，未命中引用自动追加"引用校验"提示、返回 `unverified_citations` 并置 `needs_human_review=true`。
- [x] 编写 5 个官方 Skill 的 manifest 与输入输出 schema；评测集已扩到每个 Skill 20 条（见 [data/eval_set.json](../data/eval_set.json)）。
- [x] 官方定价与数据处理协议核对：见 [PHASE0_PRICING_AND_DATA.md](PHASE0_PRICING_AND_DATA.md)，待商务报价与合同确认后回填。
- [x] 律师委托工作包与书面意见模板：见 [PHASE0_LAWYER_ENGAGEMENT.md](PHASE0_LAWYER_ENGAGEMENT.md)，待实际委托律师。
- [x] 阶段 0 评审决策书：见 [PHASE0_REVIEW_DECISION.md](PHASE0_REVIEW_DECISION.md)，待产品委员会表决。
- [ ] 覆盖智谱 GLM、豆包/火山方舟 POC，每家输出报价单、数据协议、备案/登记材料。
- [ ] DeepSeek 补充确认：非思考档位、正确参数、流式首 token 延迟、单次实际成本。
- [ ] 委托外部律师出具书面意见并回填 [PHASE0_LAWYER_CHECKLIST.md](PHASE0_LAWYER_CHECKLIST.md)。
- [ ] 完成阶段 0 评审并签署三个范围决策。
- [ ] 启动 M1：用户/租户模型、认证授权、案件档案 CRUD、数据库迁移。

## 5. 评审决策点（本页要确认的三件事）

1. 是否接受"首版只做 5 个官方 Skill、个人维权路径"的范围？
2. 是否接受"首版免费、付费墙后置"？
3. 是否接受"高风险文书一律人工复核后再交付"作为产品红线？

评审通过后，阶段 0 结束、进入 M1；若调整范围，先改 [PHASE0_P0_SCOPE.md](PHASE0_P0_SCOPE.md) 再排期。
