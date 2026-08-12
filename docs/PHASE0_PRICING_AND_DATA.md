# 阶段 0：官方定价与数据处理协议核对

> 版本：v0.1 ｜ 日期：2026-08-11 ｜ 状态：通义千问官方定价已抓取核对；DeepSeek 公开定价页为客户端渲染，价格待官方报价单；两家数据处理条款已定位官方页面，关键承诺以正式合同为准。

## 1. 通义千问（阿里云 Model Studio）官方定价

来源：[阿里云 Model Studio 模型计费页](https://help.aliyun.com/zh/model-studio/model-pricing)（2026-08-11 抓取，单价单位：元/百万 Token）。

| 模型 | 官方别名 | 输入 Token 范围 | 输入价 | 输出价 | 备注 |
|---|---|---|---|---|---|
| qwen-flash | qwen-flash-2025-07-28 | 0-128K | 0.15 | 1.5 | 非思考与思考同价；Batch 半价；上下文缓存享折扣 |
| qwen-flash | 同上 | 128K-256K | 0.6 | 6 | 同上 |
| qwen-flash | 同上 | 256K-1M | 1.2 | 12 | 同上 |
| qwen-plus | qwen-plus-2025-12-01 | 0-128K | 0.8 | 2（非思考）/ 8（思考：思维链+回答） | Batch 半价 |
| qwen-plus | 同上 | 128K-256K | 2.4 | 20 / 24 | 同上 |
| qwen-plus | 同上 | 256K-1M | 4.8 | 48 / 64 | 同上 |
| qwen3.7-flash（升级候选） | qwen3.7-flash-2026-07-15 | 0-32K | 0.2 | 0.8 | 非思考与思考同价 |
| qwen3.7-flash（升级候选） | 同上 | 32K-256K | 0.6 | 2.4 | 同上 |
| qwen3.7-plus（升级候选） | qwen3.7-plus-2026-05-26 | 0-256K | 2 | 8 / 8 | 页面显示限时 8 折，需报价单确认 |

### 1.1 单次成本估算（按 1M Token 价格换算）

| 场景 | 估算 token | qwen-flash | qwen-plus |
|---|---|---|---|
| 普通问答 | 约 0.2K 输入 + 0.6K 输出 | 约 ¥0.0010 | 约 ¥0.0014 |
| 文书生成初稿 | 约 0.5K 输入 + 2K 输出 | 约 ¥0.0031 | 约 ¥0.0044 |
| 长文书（4K 输出） | 约 1K 输入 + 4K 输出 | 约 ¥0.0062 | 约 ¥0.0088 |

结论：qwen-flash / qwen-plus 均远低于 POC 决策门槛（普通问答 ≤ ¥0.05、文书生成 ≤ ¥0.5），成本不是选型瓶颈；qwen3.7-flash 输出价更低，可作升级候选。

## 2. DeepSeek 官方定价

官方文档确认可用模型为 `deepseek-v4-flash` 与 `deepseek-v4-pro`：[DeepSeek API 文档](https://api-docs.deepseek.com/zh/quick_start/pricing)。

公开定价页为客户端渲染，本次未能抓取到具体价格，状态标记为 **[需官方报价单]**。向 DeepSeek 商务索要报价时需包含：

- 输入 / 输出单价（元 / 百万 Token）；
- 思考 token（reasoning）是否单独计费、单价；
- 上下文缓存与 Batch 价格；
- 流式与并发限制对应的商务档位；
- 最低充值或承诺消费折扣。

参考实测：一次 `max_tokens=16000` 调用约产生 1854 completion tokens（其中约 1222 思考 tokens），成本需按实际计费口径评估，不能直接套用普通模型价格。

## 3. 数据处理与协议

### 3.1 通义千问（阿里云 Model Studio）

官方隐私承诺页（[Model Studio 合规资质与隐私说明](https://help.aliyun.com/zh/model-studio/privacy-notice)）明确：

- 阿里云严格保护数据隐私，**绝不会将您的数据用于模型训练**；
- 构建应用或训练大模型过程中传输的数据经 **AES-256** 加密；
- 百炼以无保留意见通过 **SOC 2** 审计。

配套协议与合规入口：

- [阿里云服务协议](https://terms.alicdn.com/legal-agreement/terms/common_platform_service/20230728213935489/20230728213935489.html)
- [阿里云合规文档中心](https://security.aliyun.com/compliance-repository)

仍需合同层面确认：API 输入/输出留存期限、是否支持按用户删除、数据处理协议（DPA）具体条款、境内存储与数据出境承诺。

### 3.2 DeepSeek

[DeepSeek 隐私政策](https://cdn.deepseek.com/policies/en-US/deepseek-privacy-policy.html)（更新于 2026-02-10）关键条款：

- 控制者：杭州深度求索人工智能有限公司；个人信息在中国境内收集、处理与存储；
- 跨境传输将依法采取适当保护措施；
- 保留期为"提供服务所必需 + 法定/合同义务 + 合法利益（含改进和发展服务）+ 法律主张"，按数据类型和敏感度区分；
- 用户享访问、更正、删除、可携带等权利，可管理聊天历史。

[DeepSeek 服务条款](https://cdn.deepseek.com/policies/en-US/deepseek-terms-of-use.html)关键条款：

- 用户保留对 Inputs 的权利；DeepSeek 将 Outputs 的权利转让给用户；
- 用户删除账号后，DeepSeek 仍有权依法保留必要数据；
- 涉嫌违法违规的记录将依法保留并向主管机关报告。

仍需与 DeepSeek 商务/法务确认：**API 输入输出是否默认不用于训练、是否支持零留存、日志留存期限、是否可关闭记录、数据处理协议**。这是选型合同阶段最关键的一项。

## 4. 商务与法务待办

- [ ] 向阿里云索要报价单：qwen-flash / qwen-plus 及 qwen3.7 升级档，确认折扣、批量价与缓存价。
- [ ] 向 DeepSeek 索要报价单与 API 数据处理条款（训练 / 留存 / 删除 / 出境）。
- [ ] 获取两家书面数据处理协议并归档，由律师出具书面意见（见 [PHASE0_LAWYER_ENGAGEMENT.md](PHASE0_LAWYER_ENGAGEMENT.md)）。
- [ ] 把确认后的价格回填 [PHASE0_MODEL_COMPARISON.md](PHASE0_MODEL_COMPARISON.md) 供应商表。
