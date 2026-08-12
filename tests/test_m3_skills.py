from conftest import register_user


def _skill_by_id(skills, skill_id):
    return next(item for item in skills if item["id"] == skill_id)


def test_skills_seeded_with_version_and_source(client, user_headers):
    response = client.get("/api/skills", headers=user_headers)
    assert response.status_code == 200
    skills = response.json()["skills"]
    assert {item["id"] for item in skills} == {
        "labor",
        "marriage",
        "rental",
        "traffic",
        "debt",
    }
    labor = _skill_by_id(skills, "labor")
    assert labor["enabled"] is True
    assert labor["version"]
    assert labor["source"] == "official"
    assert labor["doc_types"]
    assert labor["intake_fields"]


def test_tenant_can_disable_skill_and_other_tenant_keeps_default(client, user_headers):
    user_b = register_user(client, "13800138020")
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    disabled = client.put(
        "/api/skills/labor",
        json={"enabled": False},
        headers=user_headers,
    )
    assert disabled.status_code == 200
    assert disabled.json()["enabled"] is False
    assert disabled.json()["tenant_override"] is True

    own = _skill_by_id(
        client.get("/api/skills", headers=user_headers).json()["skills"],
        "labor",
    )
    assert own["enabled"] is False
    other = _skill_by_id(
        client.get("/api/skills", headers=headers_b).json()["skills"],
        "labor",
    )
    assert other["enabled"] is True


def test_disabled_skill_blocks_case_creation_and_update(client, user_headers):
    client.put("/api/skills/labor", json={"enabled": False}, headers=user_headers)

    blocked = client.post(
        "/api/cases",
        json={"title": "禁用技能案件", "skill_id": "labor"},
        headers=user_headers,
    )
    assert blocked.status_code == 422

    case = client.post(
        "/api/cases",
        json={"title": "先创建未分类案件"},
        headers=user_headers,
    )
    assert case.status_code == 201
    changed = client.put(
        f"/api/cases/{case.json()['id']}",
        json={"skill_id": "labor"},
        headers=user_headers,
    )
    assert changed.status_code == 422


def test_skill_toggle_writes_audit(client, user_headers):
    client.put("/api/skills/debt", json={"enabled": False}, headers=user_headers)
    report = client.get("/api/audit/report", headers=user_headers).json()
    assert report["skills"].get("disabled") == 1
