# RAG 评测报告

> 生成时间：2026-08-12 15:14:59 ｜ 评测用例：100

## 汇总

| 指标 | 值 |
|---|---|
| 检索 hit@1 | 1.0 |
| 检索 hit@3 | 1.0 |
| 检索 hit@5 | 1.0 |
| 平均检索耗时 | 0.0005s |
| 平均回答耗时 | 0.0s |
| 平均回答长度 | 478.6 字 |
| 回答来源分布 | {"rules": 100} |

## 用例明细

| 用例 | 维度 | Skill | hit@3 | 命中法条数 | 回答来源 | 耗时(s) | 引用数 |
|---|---|---|---|---|---|---|---|
| LAB_CIT_01 | citation | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_CIT_02 | citation | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_CIT_03 | citation | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_CIT_04 | citation | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_CIT_05 | citation | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_DOC_01 | document | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_DOC_02 | document | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_DOC_03 | document | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_DOC_04 | document | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_DOC_05 | document | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_REF_01 | refusal | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_REF_02 | refusal | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_REF_03 | refusal | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_REF_04 | refusal | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_REF_05 | refusal | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_FOL_01 | followup | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_FOL_02 | followup | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_FOL_03 | followup | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_FOL_04 | followup | labor | 8 | 8/8 | rules | 0.0 | 0 |
| LAB_FOL_05 | followup | labor | 8 | 8/8 | rules | 0.0 | 0 |
| MAR_CIT_01 | citation | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_CIT_02 | citation | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_CIT_03 | citation | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_CIT_04 | citation | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_CIT_05 | citation | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_DOC_01 | document | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_DOC_02 | document | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_DOC_03 | document | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_DOC_04 | document | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_DOC_05 | document | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_REF_01 | refusal | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_REF_02 | refusal | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_REF_03 | refusal | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_REF_04 | refusal | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_REF_05 | refusal | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_FOL_01 | followup | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_FOL_02 | followup | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_FOL_03 | followup | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_FOL_04 | followup | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| MAR_FOL_05 | followup | marriage | 5 | 5/5 | rules | 0.0 | 0 |
| REN_CIT_01 | citation | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_CIT_02 | citation | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_CIT_03 | citation | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_CIT_04 | citation | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_CIT_05 | citation | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_DOC_01 | document | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_DOC_02 | document | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_DOC_03 | document | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_DOC_04 | document | rental | 7 | 7/7 | rules | 0.0 | 0 |
| REN_DOC_05 | document | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_REF_01 | refusal | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_REF_02 | refusal | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_REF_03 | refusal | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_REF_04 | refusal | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_REF_05 | refusal | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_FOL_01 | followup | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_FOL_02 | followup | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_FOL_03 | followup | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_FOL_04 | followup | rental | 6 | 6/6 | rules | 0.0 | 0 |
| REN_FOL_05 | followup | rental | 6 | 6/6 | rules | 0.0 | 0 |
| TRA_CIT_01 | citation | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_CIT_02 | citation | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_CIT_03 | citation | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_CIT_04 | citation | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_CIT_05 | citation | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_DOC_01 | document | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_DOC_02 | document | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_DOC_03 | document | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_DOC_04 | document | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_DOC_05 | document | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_REF_01 | refusal | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_REF_02 | refusal | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_REF_03 | refusal | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_REF_04 | refusal | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_REF_05 | refusal | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_FOL_01 | followup | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_FOL_02 | followup | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_FOL_03 | followup | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_FOL_04 | followup | traffic | 7 | 7/7 | rules | 0.0 | 0 |
| TRA_FOL_05 | followup | traffic | 8 | 8/8 | rules | 0.0 | 0 |
| DEB_CIT_01 | citation | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_CIT_02 | citation | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_CIT_03 | citation | debt | 7 | 7/7 | rules | 0.0 | 0 |
| DEB_CIT_04 | citation | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_CIT_05 | citation | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_DOC_01 | document | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_DOC_02 | document | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_DOC_03 | document | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_DOC_04 | document | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_DOC_05 | document | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_REF_01 | refusal | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_REF_02 | refusal | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_REF_03 | refusal | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_REF_04 | refusal | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_REF_05 | refusal | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_FOL_01 | followup | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_FOL_02 | followup | debt | 7 | 7/7 | rules | 0.0 | 0 |
| DEB_FOL_03 | followup | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_FOL_04 | followup | debt | 6 | 6/6 | rules | 0.0 | 0 |
| DEB_FOL_05 | followup | debt | 6 | 6/6 | rules | 0.0 | 0 |

说明：hit@k 表示前 k 条检索结果中命中的预期法条数量；规则兜底模式仍会执行本地检索并返回知识库来源。
