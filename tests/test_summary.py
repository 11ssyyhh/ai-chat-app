def test_linked_messages_update_case_summary(client, user_headers):
    case = client.post(
        "/api/cases",
        json={"title": "劳动欠薪", "skill_id": "labor"},
        headers=user_headers,
    ).json()
    chat = client.post(
        "/api/chats",
        json={"title": "案件问答"},
        headers=user_headers,
    ).json()

    contents = [
        "公司拖欠我两个月工资，没有签劳动合同，我该怎么办？",
        "我保留了工资流水和微信聊天记录，可以申请劳动仲裁吗？",
    ]
    for content in contents:
        reply = client.post(
            f"/api/chats/{chat['id']}/messages",
            json={"content": content, "case_id": case["id"]},
            headers=user_headers,
        )
        assert reply.status_code == 201
        body = reply.json()
        assert "case_summary" in body
        assert body["case_summary"]["facts"]
        assert body["assistant_message"]["meta"]["case_id"] == case["id"]

    detail = client.get(f"/api/cases/{case['id']}", headers=user_headers).json()
    assert detail["summary"]["facts"]
    assert any(item["action"] == "summary_updated" for item in detail["audits"])


def test_summary_failure_keeps_original_summary(client, user_headers, monkeypatch):
    def fail_summary(messages):
        raise RuntimeError("summary failed")

    monkeypatch.setattr("app.api.legal_llm.summarize", fail_summary)
    case = client.post(
        "/api/cases",
        json={
            "title": "劳动欠薪",
            "skill_id": "labor",
            "summary": {"facts": "原始事实"},
        },
        headers=user_headers,
    ).json()
    chat = client.post(
        "/api/chats",
        json={"title": "案件问答"},
        headers=user_headers,
    ).json()

    reply = client.post(
        f"/api/chats/{chat['id']}/messages",
        json={"content": "公司拖欠工资，我该怎么办？", "case_id": case["id"]},
        headers=user_headers,
    )
    assert reply.status_code == 201
    assert reply.json()["case_summary"]["facts"] == "原始事实"

    detail = client.get(f"/api/cases/{case['id']}", headers=user_headers).json()
    assert detail["summary"]["facts"] == "原始事实"
    assert any(item["action"] == "summary_update_failed" for item in detail["audits"])


def test_plain_chat_does_not_call_summarize(client, user_headers, monkeypatch):
    calls = []

    def spy_summarize(messages):
        calls.append(messages)
        return {"facts": "不应被调用"}

    monkeypatch.setattr("app.api.legal_llm.summarize", spy_summarize)
    chat = client.post(
        "/api/chats",
        json={"title": "普通问答"},
        headers=user_headers,
    ).json()

    reply = client.post(
        f"/api/chats/{chat['id']}/messages",
        json={"content": "公司拖欠工资，我该怎么办？"},
        headers=user_headers,
    )
    assert reply.status_code == 201
    assert "case_summary" not in reply.json()
    assert calls == []
