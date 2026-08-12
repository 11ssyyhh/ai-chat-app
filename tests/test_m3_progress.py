def _create_case(client, headers):
    response = client.post(
        "/api/cases",
        json={"title": "流程引导案件", "skill_id": "labor"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_process_plan_seeds_nodes_and_advances_stage(client, user_headers):
    case = _create_case(client, user_headers)
    initial = client.get(
        f"/api/cases/{case['id']}/progress",
        headers=user_headers,
    ).json()
    assert initial["progress"] == 0
    assert len(initial["nodes"]) == 5
    assert initial["nodes"][0]["status"] == "pending"
    assert initial["nodes"][0]["materials"]
    assert initial["nodes"][0]["deadline_at"]

    first = initial["nodes"][0]["id"]
    after_first = client.post(
        f"/api/cases/{case['id']}/progress/{first}/complete",
        headers=user_headers,
    ).json()
    assert after_first["progress"] == 20
    assert after_first["nodes"][0]["status"] == "completed"

    second = initial["nodes"][1]["id"]
    after_second = client.post(
        f"/api/cases/{case['id']}/progress/{second}/complete",
        headers=user_headers,
    ).json()
    assert after_second["progress"] == 40

    detail = client.get(f"/api/cases/{case['id']}", headers=user_headers).json()
    assert detail["stage"] == "证据收集"
    assert any(item["action"] == "stage_advanced" for item in detail["audits"])


def test_process_node_skip_and_reopen(client, user_headers):
    case = _create_case(client, user_headers)
    progress = client.get(
        f"/api/cases/{case['id']}/progress",
        headers=user_headers,
    ).json()
    node = progress["nodes"][2]

    skipped = client.post(
        f"/api/cases/{case['id']}/progress/{node['id']}/skip",
        headers=user_headers,
    ).json()
    assert skipped["nodes"][2]["status"] == "skipped"

    reopened = client.post(
        f"/api/cases/{case['id']}/progress/{node['id']}/reopen",
        headers=user_headers,
    ).json()
    assert reopened["nodes"][2]["status"] == "pending"
    assert reopened["nodes"][2]["completed_at"] is None


def test_progress_returns_deadline_reminders(client, user_headers):
    case = _create_case(client, user_headers)
    progress = client.get(
        f"/api/cases/{case['id']}/progress",
        headers=user_headers,
    ).json()
    assert progress["reminders"]
    assert all(item["kind"] in {"upcoming", "urgent", "overdue"} for item in progress["reminders"])


def test_other_user_cannot_touch_progress(client):
    from conftest import register_user

    user_a = register_user(client, "13800138040")
    user_b = register_user(client, "13800138041")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}
    case = _create_case(client, headers_a)

    assert client.get(
        f"/api/cases/{case['id']}/progress",
        headers=headers_b,
    ).status_code == 404
