"""Local BM25 legal knowledge retrieval.

Builds a lightweight lexical index over the built-in legal topics, skill
manifests, and optional JSON documents under data/knowledge/. No external
vector dependencies are required, so the app keeps working offline.
"""

from __future__ import annotations

import json
import math
import re
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
KNOWLEDGE_DIR = ROOT / "data" / "knowledge"
CJK_WORD = re.compile(r"[\u4e00-\u9fff]|[a-zA-Z0-9]+")


def _tokenize(text: str) -> list[str]:
    return [token.lower() for token in CJK_WORD.findall(text or "")]


def _trim_content(content: str, limit: int = 1200) -> str:
    content = re.sub(r"\s+", " ", content).strip()
    if len(content) <= limit:
        return content
    return content[:limit].rsplit("。", 1)[0] + "……"


def _documents_from_topics(topics: list[dict]) -> list[dict]:
    docs: list[dict] = []
    for topic in topics:
        laws = topic.get("laws") or []
        text_parts = [
            topic.get("title", ""),
            " ".join(topic.get("keywords") or []),
            " ".join(laws),
            topic.get("summary", ""),
            " ".join(topic.get("steps") or []),
            " ".join(topic.get("materials") or []),
        ]
        docs.append(
            {
                "title": topic.get("title", topic.get("id", "")),
                "content": " ".join(part for part in text_parts if part),
                "source": "法律知识库",
                "law": "、".join(laws),
                "article": "",
                "skill": topic.get("id", ""),
            }
        )
    return docs


def _documents_from_manifests(manifests: list[dict]) -> list[dict]:
    docs: list[dict] = []
    for manifest in manifests:
        laws = manifest.get("citation_scope") or []
        docs.append(
            {
                "title": manifest.get("name", manifest.get("id", "")),
                "content": " ".join(
                    part
                    for part in [
                        manifest.get("description", ""),
                        " ".join(manifest.get("trigger_keywords") or []),
                        " ".join(manifest.get("safety_rules") or []),
                        " ".join(
                            item.get("name", "") for item in manifest.get("doc_types") or []
                        ),
                        " ".join(
                            item.get("label", "") for item in manifest.get("intake_fields") or []
                        ),
                    ]
                    if part
                ),
                "source": "技能规则库",
                "law": "、".join(laws),
                "article": "",
                "skill": manifest.get("id", ""),
            }
        )
    return docs


def _documents_from_json_files() -> list[dict]:
    docs: list[dict] = []
    if not KNOWLEDGE_DIR.is_dir():
        return docs
    for path in sorted(KNOWLEDGE_DIR.glob("*.json")):
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001 - skip malformed files
            continue
        items = payload if isinstance(payload, list) else payload.get("documents", [])
        if not isinstance(items, list):
            continue
        for item in items:
            if not isinstance(item, dict) or not item.get("content"):
                continue
            docs.append(
                {
                    "title": item.get("title", path.stem),
                    "content": str(item["content"]),
                    "source": item.get("source", f"知识库文件 {path.name}"),
                    "law": item.get("law", ""),
                    "article": item.get("article", ""),
                    "skill": item.get("skill", ""),
                }
            )
    return docs


def _build_docs() -> list[dict]:
    from app.knowledge.china_laws import TOPICS
    from app.skills import load_manifests

    return (
        _documents_from_topics(TOPICS)
        + _documents_from_manifests(load_manifests())
        + _documents_from_json_files()
    )


class _BM25Index:
    def __init__(self, docs: list[dict]) -> None:
        self.docs = docs
        self.tokenized = [
            _tokenize(f"{doc.get('title', '')} {doc.get('content', '')}") for doc in docs
        ]
        self.doc_lengths = [len(tokens) for tokens in self.tokenized]
        self.avg_length = sum(self.doc_lengths) / max(len(self.docs), 1)
        self.doc_freq: dict[str, int] = {}
        for tokens in self.tokenized:
            for token in set(tokens):
                self.doc_freq[token] = self.doc_freq.get(token, 0) + 1
        self.k1 = 1.5
        self.b = 0.75

    def _idf(self, token: str) -> float:
        df = self.doc_freq.get(token, 0)
        return math.log(1 + (len(self.docs) - df + 0.5) / (df + 0.5))

    def retrieve(self, query: str, top_k: int) -> list[dict]:
        query_tokens = _tokenize(query)
        if not query_tokens or not self.docs:
            return []
        ranked: list[tuple[float, int]] = []
        for index, tokens in enumerate(self.tokenized):
            dl = self.doc_lengths[index]
            tf: dict[str, int] = {}
            for token in tokens:
                tf[token] = tf.get(token, 0) + 1
            score = 0.0
            for token in set(query_tokens):
                if token in tf:
                    numerator = tf[token] * (self.k1 + 1)
                    denominator = tf[token] + self.k1 * (
                        1 - self.b + self.b * dl / self.avg_length
                    )
                    score += self._idf(token) * numerator / denominator
            ranked.append((score, index))
        ranked.sort(key=lambda item: item[0], reverse=True)
        results: list[dict] = []
        for score, index in ranked[:top_k]:
            if score <= 0:
                continue
            doc = self.docs[index]
            results.append(
                {
                    **doc,
                    "content": _trim_content(doc["content"]),
                    "score": round(score, 4),
                }
            )
        return results


_INDEX: _BM25Index | None = None


def _ensure_index() -> _BM25Index:
    global _INDEX
    if _INDEX is None:
        _INDEX = _BM25Index(_build_docs())
    return _INDEX


def reload_index() -> None:
    """Rebuild the corpus index (used after adding data/knowledge files)."""
    global _INDEX
    _INDEX = None
    _ensure_index()


def retrieve(query: str, top_k: int = 4) -> list[dict]:
    """Return top_k retrieved knowledge chunks for the query."""
    return _ensure_index().retrieve(query, max(1, min(int(top_k), 20)))


def format_context(chunks: list[dict]) -> str:
    """Build a prompt-friendly context block from retrieved chunks."""
    if not chunks:
        return ""
    lines = ["以下是可参考的知识库片段，回答时只能使用片段内信息，并标明出处：", ""]
    for index, chunk in enumerate(chunks, start=1):
        title = (
            chunk.get("title")
            or chunk.get("law")
            or chunk.get("source")
            or "知识片段"
        )
        lines.append(f"### {index}. {title}")
        if chunk.get("law"):
            lines.append(f"- 法域：{chunk['law']}")
        if chunk.get("article"):
            lines.append(f"- 条文：{chunk['law']}第{chunk['article']}条")
        if chunk.get("source"):
            lines.append(f"- 来源：{chunk['source']}")
        lines.append(chunk.get("content", ""))
        lines.append("")
    return "\n".join(lines)


def format_reference(chunks: list[dict]) -> str:
    """Build a user-facing reference list for rule fallback answers."""
    if not chunks:
        return ""
    lines: list[str] = []
    for chunk in chunks[:5]:
        label = chunk.get("title") or chunk.get("law") or chunk.get("source")
        law = f"（{chunk['law']}）" if chunk.get("law") else ""
        lines.append(f"- {label}{law}")
    return "\n".join(lines)
