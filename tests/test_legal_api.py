from app.citation_validate import validate_citations
from app.legal_llm import _annotate_answer


def test_citation_whitelist_flags_bad_articles():
    result = validate_citations(
        "依据《中华人民共和国民法典》第七百一十条，正常使用损耗不承担赔偿责任。"
        "另见《中华人民共和国民法典》第九百九十九条。"
    )
    assert "民法典第710条" in result["verified"]
    assert "民法典第999条" in result["unverified"]


def test_citation_whitelist_flags_document_as_law():
    result = validate_citations("依据《道路交通事故认定书》第2条主张赔偿。")
    assert result["unverified"]


def test_legal_skills(client):
    response = client.get("/api/legal/skills")
    assert response.status_code == 200
    skills = response.json()["skills"]
    assert len(skills) == 5
    ids = {skill["id"] for skill in skills}
    assert ids == {"labor", "marriage", "rental", "traffic", "debt"}


def test_legal_skill_manifests(client):
    response = client.get("/api/legal/skills/manifests")
    assert response.status_code == 200
    manifests = response.json()["manifests"]
    assert len(manifests) == 5
    by_id = {item["id"]: item for item in manifests}
    assert {"labor", "marriage", "rental", "traffic", "debt"} == set(by_id)
    assert by_id["labor"]["doc_types"]
    assert by_id["labor"]["intake_fields"]
    assert "needs_human_review" in by_id["labor"]["output_schema"]


def test_annotate_answer_flags_unverified_citations():
    dirty = _annotate_answer("依据《中华人民共和国民法典》第九百九十九条主张权利。")
    assert dirty.needs_human_review is True
    assert "人工复核" in dirty.content
    assert "民法典第999条" in dirty.unverified_citations

    clean = _annotate_answer("建议先固定证据，再向法院起诉。")
    assert clean.needs_human_review is False
    assert clean.unverified_citations == []


def test_legal_ask_rules_fallback(client):
    response = client.post(
        "/api/legal/ask",
        json={
            "history": [
                {"role": "user", "content": "公司拖欠我两个月工资共18000元，没有签劳动合同，我该怎么办？"}
            ],
            "question": "我应该先收集哪些证据？",
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "rules"
    assert payload["answer"]
    assert "不构成正式法律意见" in payload["answer"]
    assert payload["risk_level"] in {"低", "中", "高"}


def test_legal_summary_rules_fallback(client):
    response = client.post(
        "/api/legal/summary",
        json={
            "messages": [
                {"role": "user", "content": "房东不退我2000元押金，理由是墙面划痕，但入住时就有。"}
            ]
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "rules"
    assert payload["skill"] == "租房纠纷"
    assert isinstance(payload["next_steps"], list)
    assert payload["next_steps"]


def test_legal_document_rules_fallback(client):
    response = client.post(
        "/api/legal/documents",
        json={
            "skill": "labor",
            "doc_type": "劳动仲裁申请书",
            "summary": {
                "facts": "公司拖欠工资18000元且未签劳动合同",
                "evidence": ["工资流水", "微信聊天记录"],
                "next_steps": ["申请劳动仲裁"],
            },
        },
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "rules"
    assert "劳动仲裁申请书" in payload["content"]
    assert "不构成正式法律意见" in payload["content"]
