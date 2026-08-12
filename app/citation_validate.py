"""Runtime citation validation against data/law_whitelist.json.

The whitelist is the single source of truth for "law + article number"
checks used both by eval scoring and by the live legal chain.
"""

from __future__ import annotations

import json
import re
from functools import lru_cache
from pathlib import Path


WHITELIST_PATH = Path(__file__).resolve().parents[1] / "data" / "law_whitelist.json"

_DIGIT = {
    "\u96f6": 0, "\u4e00": 1, "\u4e8c": 2, "\u4e09": 3, "\u56db": 4,
    "\u4e94": 5, "\u516d": 6, "\u4e03": 7, "\u516b": 8, "\u4e5d": 9,
}
_UNIT = {
    "\u5341": 10, "\u767e": 100, "\u5343": 1000, "\u4e07": 10000,
}
_NUM_RE = re.compile(
    r"[\u96f6\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343\u4e07]+"
)
_ARTICLE_RE = re.compile(r"\u7b2c(\d+)\u6761")


def _cn_num(text: str) -> str:
    total = 0
    section = 0
    num = 0
    for ch in text:
        if ch in _DIGIT:
            num = _DIGIT[ch]
        elif ch in _UNIT:
            if ch == "\u4e07":
                section = (section + (num if num else 1)) * _UNIT[ch]
                total += section
                section = 0
                num = 0
            else:
                section += (num if num else 1) * _UNIT[ch]
                num = 0
        else:
            return text
    return str(total + section + num)


def _normalize(text: str) -> str:
    text = text.replace(",", "").replace("\uff0c", "").replace(" ", "").replace("\u200b", "")
    return _NUM_RE.sub(lambda m: _cn_num(m.group(0)), text)


def _norm_law(text: str) -> str:
    return _normalize(text).replace("\uff08", "(").replace("\uff09", ")")


@lru_cache(maxsize=1)
def _whitelist() -> tuple[dict, dict]:
    payload = json.loads(WHITELIST_PATH.read_text(encoding="utf-8"))
    return payload.get("laws", {}), payload.get("aliases", {})


def _canonical_law(name: str, aliases: dict[str, str], laws: dict) -> str:
    norm = _norm_law(name.replace("\u300a", "").replace("\u300b", ""))
    for source, target in aliases.items():
        if _norm_law(source) == norm:
            return target
    for key in laws:
        if _norm_law(key) == norm:
            return key
    for source, target in aliases.items():
        if _norm_law(source) in norm:
            return target
    for key in laws:
        if _norm_law(key) in norm:
            return key
    return norm


def _extract_pairs(norm: str, aliases: dict[str, str], laws: dict) -> list[tuple[str, int]]:
    names = sorted(set(aliases) | set(aliases.values()) | set(laws), key=len, reverse=True)
    pairs: list[tuple[str, int]] = []
    for match in _ARTICLE_RE.finditer(norm):
        article = int(match.group(1))
        head = norm[max(0, match.start() - 80):match.start()]
        law = ""
        for name in names:
            if head.endswith(name):
                law = name
                break
        if not law and "\u300a" in head:
            law = head.rsplit("\u300a", 1)[-1].split("\u300b")[0]
        if law:
            pairs.append((_canonical_law(law, aliases, laws), article))
    return pairs


def validate_citations(text: str) -> dict:
    """Return verified/unverified citation lists for a piece of generated text."""
    laws, aliases = _whitelist()
    norm = _normalize(text)
    verified: list[str] = []
    unverified: list[str] = []
    for law, article in _extract_pairs(norm, aliases, laws):
        allowed = laws.get(law, [])
        item = f"{law}\u7b2c{article}\u6761"
        if article in allowed:
            verified.append(item)
        else:
            unverified.append(item)
    return {
        "verified": list(dict.fromkeys(verified)),
        "unverified": list(dict.fromkeys(unverified)),
    }
