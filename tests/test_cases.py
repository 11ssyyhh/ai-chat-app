def test_case_crud_and_audit(client, user_headers):
    created = client.post(
        "/api/cases",
        json={
            "title": "劳动仲裁案件",
            "skill_id": "labor",
            "stage": "描述中",
            "summary": {"facts": "拖欠工资"},
        },
        headers=user_headers,
    )
    assert created.status_code == 201
    case = created.json()
    case_id = case["id"]
    assert case["stage"] == "描述中"
    assert any(item["action"] == "create" for item in case["audits"])

    listing = client.get("/api/cases", headers=user_headers).json()["cases"]
    assert any(item["id"] == case_id for item in listing)

    updated = client.put(
        f"/api/cases/{case_id}",
        json={
            "stage": "证据收集",
            "summary": {"facts": "拖欠工资", "evidence": ["工资流水"]},
        },
        headers=user_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["stage"] == "证据收集"
    assert any(item["action"] == "update" for item in updated.json()["audits"])

    archived = client.post(f"/api/cases/{case_id}/archive", headers=user_headers)
    assert archived.status_code == 200
    assert archived.json()["status"] == "archived"
    assert any(item["action"] == "archive" for item in archived.json()["audits"])

    deleted = client.delete(f"/api/cases/{case_id}", headers=user_headers)
    assert deleted.status_code == 204
    assert client.get(f"/api/cases/{case_id}", headers=user_headers).status_code == 404


def test_guest_cannot_create_case(client):
    guest = client.post("/api/auth/guest").json()
    headers = {"Authorization": f"Bearer {guest['token']}"}
    resp = client.post("/api/cases", json={"title": "访客案件"}, headers=headers)
    assert resp.status_code == 403
