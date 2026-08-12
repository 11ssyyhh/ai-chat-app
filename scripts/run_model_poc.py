"""Phase 0 model POC runner for multiple OpenAI-compatible providers.

Reads questions from data/poc_questions.json (UTF-8) and writes results to
data/poc_results.json. All Chinese text travels through JSON files to avoid
console encoding issues; the script itself stays ASCII-only.

Provider config comes from environment variables:
  POC_API_KEY    API key (falls back to MY_LEGAL_LLM_API_KEY)
  POC_BASE_URL   OpenAI-compatible base URL
  POC_MODELS     comma-separated model list
  POC_OUTPUT     result file path
  POC_MAX_TOKENS completion budget per call

Usage:
  python scripts/run_model_poc.py                # DeepSeek flash + pro
  python scripts/run_model_poc.py --list-models  # print available models
"""

from __future__ import annotations

import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


ROOT = Path(__file__).resolve().parents[1]
QUESTIONS_PATH = ROOT / "data" / "poc_questions.json"


def _models_from_env() -> list[str]:
    raw = os.getenv("POC_MODELS", "").strip()
    if not raw:
        return ["deepseek-v4-flash", "deepseek-v4-pro"]
    return [item.strip() for item in raw.split(",") if item.strip()]


def list_models(client: OpenAI) -> None:
    response = client.models.list()
    for model in sorted(response.data, key=lambda m: m.id):
        print(model.id)


def run_poc(client: OpenAI, models: list[str], max_tokens: int) -> None:
    payload = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    system_prompt = payload["system_prompt"]
    questions = payload["questions"]
    output_path = Path(os.getenv("POC_OUTPUT", ROOT / "data" / "poc_results.json"))

    results = []
    for model in models:
        for item in questions:
            started = time.monotonic()
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": item["question"]},
                    ],
                    max_tokens=max_tokens,
                )
                elapsed = round(time.monotonic() - started, 2)
                choice = response.choices[0]
                message = choice.message
                content = message.content or ""
                reasoning = getattr(message, "reasoning_content", None) or ""
                usage = (
                    {
                        "prompt_tokens": response.usage.prompt_tokens,
                        "completion_tokens": response.usage.completion_tokens,
                        "total_tokens": response.usage.total_tokens,
                    }
                    if response.usage
                    else None
                )
                record = {
                    "model": model,
                    "question_id": item["id"],
                    "scenario": item["scenario"],
                    "question": item["question"],
                    "latency_s": elapsed,
                    "finish_reason": choice.finish_reason,
                    "usage": usage,
                    "reasoning_length": len(reasoning),
                    "content_length": len(content),
                    "content_preview": content[:300],
                    "content": content,
                    "error": None,
                }
            except Exception as exc:  # noqa: BLE001 - record any API failure
                elapsed = round(time.monotonic() - started, 2)
                record = {
                    "model": model,
                    "question_id": item["id"],
                    "scenario": item["scenario"],
                    "question": item["question"],
                    "latency_s": elapsed,
                    "finish_reason": None,
                    "usage": None,
                    "reasoning_length": 0,
                    "content_length": 0,
                    "content_preview": "",
                    "content": "",
                    "error": f"{type(exc).__name__}: {exc}",
                }
            results.append(record)
            print(
                f"[{record['model']}] {record['question_id']} "
                f"latency={record['latency_s']}s "
                f"finish={record['finish_reason']} "
                f"usage={record['usage']} "
                f"content_len={record['content_length']}"
            )
            if record["error"]:
                print("  ERROR:", record["error"][:300])
            else:
                print("  PREVIEW:", record["content_preview"].replace("\n", " ")[:180])

    output_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {output_path}")


def main() -> None:
    load_dotenv(ROOT / ".env")

    api_key = os.getenv("POC_API_KEY", "") or os.getenv("MY_LEGAL_LLM_API_KEY", "")
    base_url = os.getenv("POC_BASE_URL", "") or os.getenv(
        "MY_LEGAL_LLM_BASE_URL", "https://api.deepseek.com/v1"
    )
    if not api_key:
        raise SystemExit("POC_API_KEY / MY_LEGAL_LLM_API_KEY is not set.")

    client = OpenAI(api_key=api_key, base_url=base_url, timeout=180)
    if "--list-models" in sys.argv:
        list_models(client)
        return

    models = _models_from_env()
    max_tokens = int(os.getenv("POC_MAX_TOKENS", "16000"))
    run_poc(client, models, max_tokens)


if __name__ == "__main__":
    main()
