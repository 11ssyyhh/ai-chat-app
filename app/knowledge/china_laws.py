from app.legal_llm import SKILL_RULES, SKILLS
from app.skills import load_manifests


_MANIFEST_BY_ID = {item["id"]: item for item in load_manifests()}


def _build_topics():
    topics = []
    for skill in SKILLS:
        skill_id = skill["id"]
        rule = SKILL_RULES[skill_id]
        manifest = _MANIFEST_BY_ID.get(skill_id, {})
        topics.append(
            {
                "id": skill_id,
                "title": rule["name"],
                "keywords": rule["keywords"],
                "laws": manifest.get("citation_scope", []),
                "summary": manifest.get(
                    "description",
                    f"面向{rule['name']}的个人维权路径与材料准备指引。",
                ),
                "steps": rule["steps"],
                "materials": [
                    field["label"]
                    for field in manifest.get("intake_fields", [])
                    if field.get("required")
                ],
                "risk_level": "中",
            }
        )
    return topics


TOPICS = _build_topics()
