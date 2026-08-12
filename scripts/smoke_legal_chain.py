"""End-to-end smoke test for the legal chain against the real Qwen API.

Runs chat -> case summary -> document draft through app.legal_llm and writes
the outputs to data/smoke_legal_chain.md. Uses the .env QIANWEN_* config.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.legal_llm import chat, generate_document, summarize  # noqa: E402


OUTPUT = ROOT / "data" / "smoke_legal_chain.md"


def main() -> None:
    history = [
        {"role": "user", "content": "公司拖欠我两个月工资共18000元，没有签劳动合同，我该怎么办？"}
    ]
    answer = chat(history, "我已经有微信转账记录和考勤截图，够吗？")
    history.append({"role": "assistant", "content": answer.content})
    history.append({"role": "user", "content": "工资条没有，只有转账记录，申请仲裁需要注意什么？"})
    answer2 = chat(history[:-1], "工资条没有，只有转账记录，申请仲裁需要注意什么？")
    history.append({"role": "assistant", "content": answer2.content})

    summary = summarize(history)
    document = generate_document("labor", summary, "劳动仲裁申请书")

    lines = [
        "# 最小链路冒烟测试（qwen-flash）",
        "",
        f"- chat.source = {answer.source}（错误：{answer.error or '无'}）",
        f"- followup.source = {answer2.source}（错误：{answer2.error or '无'}）",
        f"- summary.source = {summary.get('source')}",
        f"- summary.skill = {summary.get('skill')}",
        f"- document.source = {document.source}（错误：{document.error or '无'}）",
        "",
        "## 1. 首轮回答",
        "",
        answer.content,
        "",
        "## 2. 追问回答",
        "",
        answer2.content,
        "",
        "## 3. 案情摘要",
        "",
        "```json",
        __import__("json").dumps(summary, ensure_ascii=False, indent=2),
        "```",
        "",
        "## 4. 文书初稿",
        "",
        document.content,
        "",
    ]
    OUTPUT.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {OUTPUT}")
    print(f"chat={answer.source} followup={answer2.source} summary={summary.get('source')} doc={document.source}")


if __name__ == "__main__":
    main()
