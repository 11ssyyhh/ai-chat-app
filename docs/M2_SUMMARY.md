# M2 问答与证据：开发摘要

> 版本：v0.1 ｜ 日期：2026-08-11 ｜ 状态：进行中，核心链路已可演示

## 已完成

- 证据清单后端：新增、列表、更新、删除、文件上传、导出编号清单；文件按租户/案件/证据项隔离存储。
- 问答摘要回写：关联案件的问答自动调用 `legal_llm.summarize`，合并更新 `cases.summary` 并写入 `summary_updated` 审计；失败时降级不中断。
- 案件-会话关联：`send_message` 支持 `case_id`，响应返回最新 `case_summary`。
- 前端：案件详情增加证据清单与摘要面板，问答发送后自动刷新摘要。
- PostgreSQL：本机 PostgreSQL 16 真机验证 Alembic 建表、SQLite→PG 迁移、注册/建案/问答/证据全链路。

## 验证

```bash
python -m pytest tests -q
```

结果：`28 passed, 1 skipped`（跳过项为未设置 PG 专用标记时的集成测试）。

PostgreSQL 集成测试：

```bash
$env:MY_LEGAL_PG_TEST_URL="postgresql+psycopg://postgres@127.0.0.1:5433/my_legal"
python -m pytest tests/test_postgres_integration.py -q -s
```

## 下一步

- 10 条追问持续更新摘要的验收口径测试。
- 文件病毒扫描与对象存储抽象。
- 证据必填字段规则与完整度计算。
- 案情摘要质量评测与人工复核标记。
