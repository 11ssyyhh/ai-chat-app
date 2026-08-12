from conftest import register_user


def _create_case(client, headers):
    response = client.post(
        "/api/cases",
        json={"title": "兜底工单案件", "skill_id": "debt"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_support_ticket_and_feedback_flow(client, user_headers):
    case = _create_case(client, user_headers)
    created = client.post(
        "/api/support/tickets",
        json={
            "subject": "需要人工复核",
            "description": "对方失联且金额较大，需要人工介入。",
            "case_id": case["id"],
            "priority": "urgent",
        },
        headers=user_headers,
    )
    assert created.status_code == 201
    ticket = created.json()
    assert ticket["status"] == "open"
    assert ticket["priority"] == "urgent"

    listing = client.get("/api/support/tickets", headers=user_headers).json()
    assert [item["id"] for item in listing["tickets"]] == [ticket["id"]]

    resolved = client.put(
        f"/api/support/tickets/{ticket['id']}",
        json={"status": "resolved", "resolution": "已转交人工坐席处理"},
        headers=user_headers,
    )
    assert resolved.status_code == 200
    assert resolved.json()["status"] == "resolved"
    assert resolved.json()["resolved_at"]

    feedback = client.post(
        "/api/feedback",
        json={
            "target_type": "case",
            "target_id": case["id"],
            "case_id": case["id"],
            "rating": 5,
            "category": "准确",
            "comment": "流程清晰",
        },
        headers=user_headers,
    )
    assert feedback.status_code == 201
    assert feedback.json()["rating"] == 5

    report = client.get("/api/audit/report", headers=user_headers).json()
    assert report["support"]["by_status"]["resolved"] == 1
    assert report["feedback"]["count"] == 1
    assert report["feedback"]["avg_rating"] == 5.0
    assert report["case_audits"].get("support_ticket_created") == 1
    assert report["feedback_categories"].get("准确") == 1

    case_detail = client.get(f"/api/cases/{case['id']}", headers=user_headers).json()
    assert any(item["action"] == "support_ticket_created" for item in case_detail["audits"])


def test_support_tenant_isolation_and_guest_denied(client):
    user_a = register_user(client, "13800138050")
    user_b = register_user(client, "13800138051")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    ticket = client.post(
        "/api/support/tickets",
        json={"subject": "A 的工单", "description": "仅 A 可见"},
        headers=headers_a,
    ).json()
    assert client.get(
        f"/api/support/tickets/{ticket['id']}",
        headers=headers_b,
    ).status_code == 404

    guest = client.post("/api/auth/guest").json()
    guest_headers = {"Authorization": f"Bearer {guest['token']}"}
    assert client.post(
        "/api/support/tickets",
        json={"subject": "访客工单", "description": "应被拒绝"},
        headers=guest_headers,
    ).status_code == 403


def test_feedback_validates_rating_and_target(client, user_headers):
    invalid_rating = client.post(
        "/api/feedback",
        json={"target_type": "case", "rating": 9, "comment": "bad"},
        headers=user_headers,
    )
    assert invalid_rating.status_code == 422
    invalid_target = client.post(
        "/api/feedback",
        json={"target_type": "unknown", "rating": 3},
        headers=user_headers,
    )
    assert invalid_target.status_code == 422
