"""Official skill manifests for the AI legal assistant."""

from __future__ import annotations

import json
from pathlib import Path


MANIFEST_DIR = Path(__file__).resolve().parent / "manifests"


def load_manifests() -> list[dict]:
    manifests = []
    for path in sorted(MANIFEST_DIR.glob("*.json")):
        manifests.append(json.loads(path.read_text(encoding="utf-8")))
    return manifests


def get_manifest(skill_id: str) -> dict | None:
    path = MANIFEST_DIR / f"{skill_id}.json"
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))
