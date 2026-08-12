"""Phase 0 eval runner: run the unified eval set against one or more models.

Reads data/eval_set.json (UTF-8) and writes raw responses to the output file.
Supports resume (skips successfully recorded cases) and retry with backoff so
long runs survive rate limits and timeouts.

Env:
  POC_API_KEY / MY_LEGAL_LLM_API_KEY
  POC_BASE_URL / MY_LEGAL_LLM_BASE_URL
  POC_MODELS      comma-separated model list
  POC_OUTPUT      result file path
  POC_MAX_TOKENS  completion budget per call (default 16000)
  POC_RETRIES     retry count per call (default 4)
  POC_DELAY       sleep seconds between calls (default 0)
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


ROOT = Path(__file__).resolve().parents[1]
EVAL_PATH = ROOT / "data" / "eval_set.json"


def _models_from_env() -> list[str]:
    raw = os.getenv("POC_MODELS", "").strip()
    if not raw:
        return ["deepseek-v4-flash", "deepseek-v4-pro"]
    return [item.strip() for item in raw.split(",") if item.strip()]


def _load_existing(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - corrupted partial file is discarded
        return []


def main() -> None:
    load_dotenv(ROOT / ".env")

    api_key = os.getenv("POC_API_KEY", "") or os.getenv("MY_LEGAL_LLM_API_KEY", "")
    base_url = os.getenv("POC_BASE_URL", "") or os.getenv(
        "MY_LEGAL_LLM_BASE_URL", "https://api.deepseek.com/v1"
    )
    if not api_key:
        raise SystemExit("POC_API_KEY / MY_LEGAL_LLM_API_KEY is not set.")

    eval_payload = json.loads(EVAL_PATH.read_text(encoding="utf-8"))
    system_prompt = eval_payload["system_prompt"]
    cases = eval_payload["cases"]
    models = _models_from_env()
    max_tokens = int(os.getenv("POC_MAX_TOKENS", "16000"))
    retries = int(os.getenv("POC_RETRIES", "4"))
    delay = float(os.getenv("POC_DELAY", "0"))
    output_path = Path(os.getenv("POC_OUTPUT", ROOT / "data" / "eval_results.json"))

    client = OpenAI(api_key=api_key, base_url=base_url, timeout=180)
    results = _load_existing(output_path)
    done = {
        (record["model"], record["case_id"])
        for record in results
        if not record.get("error") and record.get("content")
    }

    for model in models:
        for case in cases:
            key = (model, case["id"])
            if key in done:
                print(f"[{model}] {case['id']} skip (resume)")
                continue

            messages = [{"role": "system", "content": system_prompt}]
            messages.extend(case.get("history", []))
            messages.append({"role": "user", "content": case["question"]})

            started = time.monotonic()
            record: dict | None = None
            for attempt in range(1, retries + 1):
                try:
                    response = client.chat.completions.create(
                        model=model,
                        messages=messages,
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
                        "case_id": case["id"],
                        "dimension": case["dimension"],
                        "skill": case["skill"],
                        "latency_s": elapsed,
                        "finish_reason": choice.finish_reason,
                        "usage": usage,
                        "reasoning_length": len(reasoning),
                        "content_length": len(content),
                        "content": content,
                        "error": None,
                    }
                    break
                except Exception as exc:  # noqa: BLE001 - retry then record
                    if attempt >= retries:
                        elapsed = round(time.monotonic() - started, 2)
                        record = {
                            "model": model,
                            "case_id": case["id"],
                            "dimension": case["dimension"],
                            "skill": case["skill"],
                            "latency_s": elapsed,
                            "finish_reason": None,
                            "usage": None,
                            "reasoning_length": 0,
                            "content_length": 0,
                            "content": "",
                            "error": f"{type(exc).__name__}: {exc}",
                        }
                    else:
                        time.sleep(3 * attempt)

            assert record is not None
            results.append(record)
            print(
                f"[{record['model']}] {record['case_id']} {record['dimension']} "
                f"{record['latency_s']}s usage={record['usage']}"
            )
            if delay:
                time.sleep(delay)

        output_path.write_text(
            json.dumps(results, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"Checkpoint wrote {output_path} after {model}")

    output_path.write_text(
        json.dumps(results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    print(f"Wrote {output_path}")


if __name__ == "__main__":
    main()
