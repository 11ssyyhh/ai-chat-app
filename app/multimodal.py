"""Vision and audio multimodal helpers.

Vision analysis uses the Qwen OpenAI-compatible vision model when
QIANWEN_LLM_ENABLED=true. Audio transcription uses the OpenAI-compatible
/audio/transcriptions endpoint when the same master switch is enabled. TTS is
optional and controlled by QIANWEN_TTS_ENABLED. Every capability falls back to
a clear message when it is disabled or the API call fails.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _client() -> OpenAI | None:
    enabled = os.getenv("QIANWEN_LLM_ENABLED", "false").lower() == "true"
    api_key = os.getenv("QIANWEN_LLM_API_KEY", "")
    if not enabled or not api_key:
        return None
    base_url = os.getenv(
        "QIANWEN_LLM_BASE_URL",
        "https://dashscope.aliyuncs.com/compatible-mode/v1",
    )
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120)


def _vision_model() -> str:
    return os.getenv("QIANWEN_VL_MODEL", "qwen-vl-plus")


def _audio_model() -> str:
    return os.getenv("QIANWEN_AUDIO_MODEL", "qwen-audio-turbo")


def _tts_enabled() -> bool:
    return os.getenv("QIANWEN_TTS_ENABLED", "false").lower() == "true"


def _tts_model() -> str:
    return os.getenv("QIANWEN_TTS_MODEL", "qwen-tts")


def capability_status() -> dict:
    """Return which multimodal capabilities are available in this environment."""
    client_available = _client() is not None
    return {
        "vision": client_available,
        "audio": client_available,
        "tts": client_available and _tts_enabled(),
        "audio_model": _audio_model() if client_available else None,
        "tts_model": _tts_model() if client_available and _tts_enabled() else None,
    }


VISION_SYSTEM = """你是法律证据视觉分析助手。请只输出 JSON：
{"summary": "...", "ocr": "...", "objects": ["..."], "risk": "低|中|高"}
规则：只描述图片中可见的事实，不猜测；OCR 只返回图片中真实出现的文字；
图片中没有文字时 ocr 为空字符串；不要输出 JSON 之外的内容。"""


def analyze_image(
    data_url: str,
    filename: str = "image.jpg",
    mime: str = "image/jpeg",
) -> dict:
    """Analyze one image: summary, OCR text, objects and risk level."""
    client = _client()
    if client is None:
        return {
            "summary": "视觉模块未启用：配置 QIANWEN_LLM_ENABLED=true 与 QIANWEN_LLM_API_KEY 后可自动识别图片内容。",
            "ocr": "",
            "objects": [],
            "risk": "低",
            "source": "disabled",
            "filename": filename,
        }
    try:
        response = client.chat.completions.create(
            model=_vision_model(),
            messages=[
                {"role": "system", "content": VISION_SYSTEM},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": f"请分析这张证据图片（{filename}）："},
                        {"type": "image_url", "image_url": {"url": data_url}},
                    ],
                },
            ],
            max_tokens=1000,
            temperature=0.2,
        )
        content = response.choices[0].message.content or ""
        return _parse_vision(content, filename)
    except Exception as exc:  # noqa: BLE001 - fall back on any API failure
        return {
            "summary": f"视觉分析失败：{exc}",
            "ocr": "",
            "objects": [],
            "risk": "低",
            "source": "error",
            "error": str(exc),
            "filename": filename,
        }


def _parse_vision(content: str, filename: str) -> dict:
    try:
        start = content.find("{")
        end = content.rfind("}")
        if start != -1 and end > start:
            data = json.loads(content[start : end + 1])
            return {
                "summary": str(data.get("summary", "")),
                "ocr": str(data.get("ocr", "")),
                "objects": data.get("objects", []) or [],
                "risk": str(data.get("risk", "低")),
                "source": "vision",
                "filename": filename,
            }
    except Exception:  # noqa: BLE001
        pass
    return {
        "summary": content.strip()[:800] or "视觉模块已启用，但模型未返回结构化内容。",
        "ocr": "",
        "objects": [],
        "risk": "低",
        "source": "vision",
        "filename": filename,
    }


def transcribe_audio(
    file_content: bytes,
    filename: str,
    mime: str = "audio/mpeg",
) -> dict:
    """Transcribe one audio file through the OpenAI-compatible ASR endpoint."""
    client = _client()
    if client is None:
        return {
            "text": "听觉模块未启用：配置 QIANWEN_LLM_ENABLED=true 与 QIANWEN_LLM_API_KEY 后可使用音频转写。",
            "source": "disabled",
        }
    try:
        response = client.audio.transcriptions.create(
            model=_audio_model(),
            file=(filename, file_content, mime),
        )
        text = (response.text or "").strip()
        return {"text": text, "source": "audio"}
    except Exception as exc:  # noqa: BLE001
        return {
            "text": f"音频转写失败：{exc}",
            "source": "error",
            "error": str(exc),
        }


def synthesize_speech(text: str) -> tuple[bytes | None, str | None, str]:
    """Synthesize speech; returns (content, media_type, error)."""
    client = _client()
    if client is None or not _tts_enabled():
        return None, None, "语音合成未启用：配置 QIANWEN_TTS_ENABLED=true"
    try:
        response = client.audio.speech.create(
            model=_tts_model(),
            voice=os.getenv("QIANWEN_TTS_VOICE", "alloy"),
            input=text[:4000],
        )
        return response.content, "audio/mpeg", ""
    except Exception as exc:  # noqa: BLE001
        return None, None, f"语音合成失败：{exc}"
