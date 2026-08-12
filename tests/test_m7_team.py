from conftest import register_user


def _create_case(client, headers):
    response = client.post(
        "/api/cases",
        json={"title": "M7协作案件", "skill_id": "labor"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_team_member_lifecycle(client, user_headers):
    members = client.get("/api/team/members", headers=user_headers).json()["members"]
    assert len(members) == 1
    assert members[0]["role"] == "主办律师"

    created = client.post(
        "/api/team/members",
        json={"phone": "13800138110", "name": "协办李", "role": "协办律师"},
        headers=user_headers,
    )
    assert created.status_code == 201
    member = created.json()["member"]
    assert member["role"] == "协办律师"

    updated = client.put(
        f"/api/team/members/{member['user_id']}",
        json={"role": "助理"},
        headers=user_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["member"]["role"] == "助理"

    duplicate = client.post(
        "/api/team/members",
        json={"phone": "13800138110", "name": "重复", "role": "协办律师"},
        headers=user_headers,
    )
    assert duplicate.status_code == 409


def test_task_flow_with_comments_and_approval(client, user_headers):
    case = _create_case(client, user_headers)
    member = client.post(
        "/api/team/members",
        json={"phone": "13800138111", "name": "助理王", "role": "助理"},
        headers=user_headers,
    ).json()["member"]

    task = client.post(
        "/api/team/tasks",
        json={
            "case_id": case["id"],
            "title": "准备起诉状",
            "description": "结合证据整理",
            "assignee_id": member["user_id"],
            "priority": "high",
            "due_at": "2026-08-20",
        },
        headers=user_headers,
    )
    assert task.status_code == 201
    task_id = task.json()["task"]["id"]

    comment = client.post(
        f"/api/team/tasks/{task_id}/comments",
        json={"content": "@助理王 请尽快完成"},
        headers=user_headers,
    )
    assert comment.status_code == 201
    comments = client.get(
        f"/api/team/tasks/{task_id}/comments",
        headers=user_headers,
    ).json()["comments"]
    assert len(comments) == 1

    completed = client.post(
        f"/api/team/tasks/{task_id}/complete",
        headers=user_headers,
    )
    assert completed.status_code == 200
    assert completed.json()["task"]["status"] == "completed"

    approved = client.post(
        f"/api/team/tasks/{task_id}/approve",
        headers=user_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["task"]["approval_status"] == "approved"

    listed = client.get(
        f"/api/team/tasks?case_id={case['id']}",
        headers=user_headers,
    ).json()["tasks"]
    assert len(listed) == 1


def test_knowledge_versions_and_search(client, user_headers):
    created = client.post(
        "/api/team/knowledge",
        json={
            "title": "劳动仲裁口径",
            "category": "法院口径",
            "content": "拖欠工资案件举证责任规则",
            "tags": ["劳动", "举证"],
            "status": "published",
        },
        headers=user_headers,
    )
    assert created.status_code == 201
    article_id = created.json()["article"]["id"]
    assert created.json()["article"]["version"] == 1

    updated = client.put(
        f"/api/team/knowledge/{article_id}",
        json={
            "content": "拖欠工资案件举证责任规则（更新版）",
            "tags": ["劳动", "举证", "更新"],
        },
        headers=user_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["article"]["version"] == 2

    versions = client.get(
        f"/api/team/knowledge/{article_id}/versions",
        headers=user_headers,
    ).json()["versions"]
    assert len(versions) == 1
    assert versions[0]["version"] == 1

    search = client.get("/api/team/knowledge?q=举证", headers=user_headers).json()["articles"]
    assert any(item["id"] == article_id for item in search)


def test_case_knowledge_extract(client, user_headers):
    case = _create_case(client, user_headers)
    client.post(
        f"/api/cases/{case['id']}/closure",
        json={
            "result": "胜诉",
            "report": "法院支持工资请求",
            "archived_checklist": [],
        },
        headers=user_headers,
    )

    extracted = client.post(
        f"/api/cases/{case['id']}/knowledge/extract",
        headers=user_headers,
    )
    assert extracted.status_code == 200
    article = extracted.json()["article"]
    assert article["category"] == "胜诉案例"
    assert article["source_case_id"] == case["id"]
    assert "法院支持工资请求" in article["content"]


def test_team_tenant_isolation(client):
    user_a = register_user(client, "13800138120")
    user_b = register_user(client, "13800138121")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    case = _create_case(client, headers_a)
    client.post(
        "/api/team/tasks",
        json={"case_id": case["id"], "title": "A任务"},
        headers=headers_a,
    )
    client.post(
        "/api/team/knowledge",
        json={"title": "A知识", "category": "办案指引", "content": "内部"},
        headers=headers_a,
    )

    assert client.get("/api/team/tasks", headers=headers_b).json()["tasks"] == []
    assert client.get("/api/team/knowledge", headers=headers_b).json()["articles"] == []
