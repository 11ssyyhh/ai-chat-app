from conftest import register_user


def _create_case(client, headers, skill_id="labor", title="文书案件"):
    response = client.post(
        "/api/cases",
        json={"title": title, "skill_id": skill_id},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def _create_draft(client, case_id, headers, intake=None, doc_type="劳动仲裁申请书"):
    return client.post(
        f"/api/cases/{case_id}/documents",
        json={"doc_type": doc_type, "intake": intake or {}},
        headers=headers,
    )


def test_document_completeness_gate_generate_and_review(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    blocked = _create_draft(client, case_id, user_headers)
    assert blocked.status_code == 422
    detail = blocked.json()["detail"]
    assert detail["message"] == "缺少必填信息"
    assert detail["completeness"]["complete"] is False
    assert {item["key"] for item in detail["completeness"]["missing"]} == {
        "employer",
        "has_contract",
    }

    created = _create_draft(
        client,
        case_id,
        user_headers,
        {"employer": "某科技有限公司", "has_contract": True},
    )
    assert created.status_code == 201
    draft = created.json()
    assert draft["status"] == "pending_review"
    assert draft["needs_human_review"] is True
    assert "劳动仲裁申请书" in draft["content"]
    assert "不构成正式法律意见" in draft["content"]
    assert draft["completeness"]["complete"] is True
    assert [audit["action"] for audit in draft["audits"]] == ["generate"]

    listing = client.get(f"/api/cases/{case_id}/documents", headers=user_headers)
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()["documents"]] == [draft["id"]]

    edited = client.put(
        f"/api/cases/{case_id}/documents/{draft['id']}",
        json={"content": "# 修改后的草稿"},
        headers=user_headers,
    )
    assert edited.status_code == 200
    assert edited.json()["status"] == "pending_review"
    assert edited.json()["reviewed_by"] is None

    approved = client.post(
        f"/api/cases/{case_id}/documents/{draft['id']}/review",
        json={"decision": "approved", "feedback": "核对后通过"},
        headers=user_headers,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"
    assert approved.json()["reviewed_by"]
    assert approved.json()["feedback"] == "核对后通过"

    rejected_without_feedback = client.post(
        f"/api/cases/{case_id}/documents/{draft['id']}/review",
        json={"decision": "rejected"},
        headers=user_headers,
    )
    assert rejected_without_feedback.status_code == 400


def test_document_rejection_and_delete(client, user_headers):
    case = _create_case(client, user_headers)
    draft = _create_draft(
        client,
        case["id"],
        user_headers,
        {"employer": "某公司", "has_contract": False},
    ).json()

    rejected = client.post(
        f"/api/cases/{case['id']}/documents/{draft['id']}/review",
        json={"decision": "rejected", "feedback": "事实信息不足"},
        headers=user_headers,
    )
    assert rejected.status_code == 200
    assert rejected.json()["status"] == "rejected"
    assert "事实信息不足" in rejected.json()["feedback"]

    deleted = client.delete(
        f"/api/cases/{case['id']}/documents/{draft['id']}",
        headers=user_headers,
    )
    assert deleted.status_code == 204
    assert client.get(
        f"/api/cases/{case['id']}/documents",
        headers=user_headers,
    ).json()["documents"] == []


def test_document_tenant_isolation(client):
    user_a = register_user(client, "13800138030")
    user_b = register_user(client, "13800138031")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}
    case = _create_case(client, headers_a)

    assert client.get(
        f"/api/cases/{case['id']}/documents",
        headers=headers_b,
    ).status_code == 404
    assert client.post(
        f"/api/cases/{case['id']}/documents",
        json={"doc_type": "劳动仲裁申请书", "intake": {"employer": "A", "has_contract": True}},
        headers=headers_b,
    ).status_code == 404
