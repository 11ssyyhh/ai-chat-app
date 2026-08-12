"""Evaluate the local RAG retrieval and the app chat chain.

Runs against data/eval_set.json so it works without an API key (rules
fallback). Pass --llm to let the configured QIANWEN_LLM_* env call the model;
--rules is the default.

Outputs:
  data/eval_rag_results.json
  docs/EVAL_RAG_REPORT.md
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _expected_laws(case: dict, manifests: dict[str, dict]) -> list[str]:
    names: set[str] = set()
    for key_point in case.get("key_points", []):
        if re.search(r"法|条例|通则|解释|通知", key_point):
            names.add(key_point)
    manifest = manifests.get(case.get("skill", ""), {})
    names.update(manifest.get("citation_scope", []))
    return sorted(name for name in names if name)


def _write_report(report: dict, results: list[dict]) -> None:
    lines = [
        "# RAG 评测报告",
        "",
        f"> 生成时间：{report['generated_at']} ｜ 评测用例：{report['total_cases']}",
        "",
        "## 汇总",
        "",
        "| 指标 | 值 |",
        "|---|---|",
        f"| 检索 hit@1 | {report['hit_rate_at_1']} |",
        f"| 检索 hit@3 | {report['hit_rate_at_3']} |",
        f"| 检索 hit@5 | {report['hit_rate_at_5']} |",
        f"| 平均检索耗时 | {report['retrieval_time_avg_s']}s |",
        f"| 平均回答耗时 | {report['answer_time_avg_s']}s |",
        f"| 平均回答长度 | {report['answer_length_avg']} 字 |",
        f"| 回答来源分布 | {json.dumps(report['source_distribution'], ensure_ascii=False)} |",
        "",
        "## 用例明细",
        "",
        "| 用例 | 维度 | Skill | hit@3 | 命中法条数 | 回答来源 | 耗时(s) | 引用数 |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for item in results:
        lines.append(
            "| {case_id} | {dimension} | {skill} | {hit_at_3} | {hit_count}/{expected} | "
            "{answer_source} | {answer_time_s} | {citation_count} |".format(
                case_id=item["case_id"],
                dimension=item.get("dimension", "-"),
                skill=item.get("skill", "-"),
                hit_at_3=item["hit_at_3"],
                hit_count=item["hit_count"],
                expected=item["expected_count"],
                answer_source=item["answer_source"],
                answer_time_s=item["answer_time_s"],
                citation_count=item["citation_count"],
            )
        )
    lines.append("")
    lines.append("说明：hit@k 表示前 k 条检索结果中命中的预期法条数量；规则兜底模式仍会执行本地检索并返回知识库来源。")
    report_path = ROOT / "docs" / "EVAL_RAG_REPORT.md"
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {report_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate local RAG + app chain.")
    parser.add_argument(
        "--llm",
        action="store_true",
        help="Use the configured QIANWEN_LLM_* model; default is rules fallback.",
    )
    parser.add_argument("--top-k", type=int, default=5, help="Retrieval top-k.")
    args = parser.parse_args()

    if not args.llm:
        os.environ["QIANWEN_LLM_ENABLED"] = "false"

    from app import rag
    from app.legal_llm import chat
    from app.skills import load_manifests

    eval_path = ROOT / "data" / "eval_set.json"
    eval_payload = json.loads(eval_path.read_text(encoding="utf-8"))
    cases = eval_payload["cases"]
    manifests = {item["id"]: item for item in load_manifests()}
    top_k = max(1, min(args.top_k, 20))

    results: list[dict] = []
    for case in cases:
        expected = _expected_laws(case, manifests)
        started = time.monotonic()
        chunks = rag.retrieve(case["question"], top_k=top_k)
        retrieval_time = round(time.monotonic() - started, 4)
        texts = [
            f"{chunk.get('title', '')} {chunk.get('content', '')} {chunk.get('law', '')}"
            for chunk in chunks
        ]
        hit_counts = {
            k: sum(1 for name in expected if any(name in text for text in texts[:k]))
            for k in (1, 3, 5)
        }
        started = time.monotonic()
        answer = chat([], case["question"])
        answer_time = round(time.monotonic() - started, 4)
        results.append(
            {
                "case_id": case["id"],
                "skill": case.get("skill", ""),
                "dimension": case.get("dimension", ""),
                "expected_laws": expected,
                "expected_count": len(expected),
                "hit_count": sum(1 for name in expected if any(name in text for text in texts)),
                "hit_at_1": hit_counts[1],
                "hit_at_3": hit_counts[3],
                "hit_at_5": hit_counts[5],
                "retrieved": [
                    {
                        "title": chunk.get("title", ""),
                        "law": chunk.get("law", ""),
                        "score": chunk.get("score", 0),
                    }
                    for chunk in chunks
                ],
                "retrieval_time_s": retrieval_time,
                "answer_source": answer.source,
                "answer_time_s": answer_time,
                "answer_length": len(answer.content),
                "citation_count": len(answer.citations),
                "retrieved_source_count": len(answer.retrieved_sources),
                "needs_human_review": answer.needs_human_review,
            }
        )

    total = len(results)

    def avg(key: str) -> float:
        return round(sum(item[key] for item in results) / total, 4) if total else 0.0

    source_distribution: dict[str, int] = {}
    for item in results:
        source_distribution[item["answer_source"]] = (
            source_distribution.get(item["answer_source"], 0) + 1
        )

    report = {
        "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "total_cases": total,
        "hit_rate_at_1": round(sum(item["hit_at_1"] > 0 for item in results) / total, 4)
        if total
        else 0,
        "hit_rate_at_3": round(sum(item["hit_at_3"] > 0 for item in results) / total, 4)
        if total
        else 0,
        "hit_rate_at_5": round(sum(item["hit_at_5"] > 0 for item in results) / total, 4)
        if total
        else 0,
        "retrieval_time_avg_s": avg("retrieval_time_s"),
        "answer_time_avg_s": avg("answer_time_s"),
        "answer_length_avg": round(avg("answer_length"), 1),
        "source_distribution": source_distribution,
    }

    output_path = ROOT / "data" / "eval_rag_results.json"
    output_path.write_text(
        json.dumps({"report": report, "cases": results}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {output_path}")
    _write_report(report, results)
    print(
        "Summary: hit@1={hit1} hit@3={hit3} hit@5={hit5} cases={total}".format(
            hit1=report["hit_rate_at_1"],
            hit3=report["hit_rate_at_3"],
            hit5=report["hit_rate_at_5"],
            total=total,
        )
    )


if __name__ == "__main__":
    main()
