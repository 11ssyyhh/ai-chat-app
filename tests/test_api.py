from app.legal_llm import LegalAnswer


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_agents_and_knowledge(client):
    agents = client.get("/api/agents").json()["agents"]
    assert len(agents) >= 2
    assert any(agent["name"] == "中国法律专员" for agent in agents)

    topics = client.get("/api/knowledge").json()["topics"]
    assert len(topics) == 5
    ids = {topic["id"] for topic in topics}
    assert ids == {"labor", "marriage", "rental", "traffic", "debt"}
    assert topics[0]["steps"]
    assert topics[0]["materials"]


def test_chat_routes_legal_agent(client, user_headers):
    chat = client.post(
        "/api/chats",
        json={"title": "维权问答"},
        headers=user_headers,
    ).json()
    chat_id = chat["id"]

    reply = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"content": "公司拖欠我两个月工资，我该怎么办？"},
        headers=user_headers,
    )
    assert reply.status_code == 201
    payload = reply.json()
    assert payload["user_message"]["role"] == "user"
    assert payload["assistant_message"]["role"] == "assistant"
    assert any(item["agent"] == "中国法律专员" for item in payload["agent_trace"])
    assert "劳动纠纷" in payload["assistant_message"]["content"]


def test_chat_can_link_case(client, user_headers):
    case = client.post(
        "/api/cases",
        json={"title": "工资拖欠", "skill_id": "labor"},
        headers=user_headers,
    ).json()
    chat = client.post(
        "/api/chats",
        json={"title": "案件问答"},
        headers=user_headers,
    ).json()

    reply = client.post(
        f"/api/chats/{chat['id']}/messages",
        json={"content": "需要保留哪些证据？", "case_id": case["id"]},
        headers=user_headers,
    )
    assert reply.status_code == 201
    assert reply.json()["assistant_message"]["meta"]["case_id"] == case["id"]

    guest = client.post("/api/auth/guest").json()
    guest_headers = {"Authorization": f"Bearer {guest['token']}"}
    guest_chat = client.post(
        "/api/chats",
        json={"title": "访客问答"},
        headers=guest_headers,
    ).json()
    denied = client.post(
        f"/api/chats/{guest_chat['id']}/messages",
        json={"content": "需要保留哪些证据？", "case_id": case["id"]},
        headers=guest_headers,
    )
    assert denied.status_code == 403


def test_chat_second_turn_passes_history_to_llm(client, user_headers, monkeypatch):
    captured = []

    def fake_chat(history, question, images=None):
        captured.append({"history": history, "question": question})
        return LegalAnswer(content=f"回复：{question}", source="rules")

    monkeypatch.setattr("app.agents.china_law.chat", fake_chat)

    chat = client.post(
        "/api/chats",
        json={"title": "多轮问答"},
        headers=user_headers,
    ).json()
    chat_id = chat["id"]

    first = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"content": "公司拖欠我两个月工资，我该怎么办？"},
        headers=user_headers,
    )
    assert first.status_code == 201
    assert captured[0]["history"] == []

    second = client.post(
        f"/api/chats/{chat_id}/messages",
        json={"content": "我需要准备哪些证据？"},
        headers=user_headers,
    )
    assert second.status_code == 201
    assert captured[1]["history"] == [
        {"role": "user", "content": "公司拖欠我两个月工资，我该怎么办？"},
        {"role": "assistant", "content": "回复：公司拖欠我两个月工资，我该怎么办？"},
    ]
    assert captured[1]["question"] == "我需要准备哪些证据？"


def test_multipart_chat_passes_history_without_duplication(
    client, user_headers, monkeypatch
):
    captured = []

    def fake_chat(history, question, images=None):
        captured.append({"history": history, "question": question})
        return LegalAnswer(content=f"回复：{question}", source="rules")

    monkeypatch.setattr("app.legal_llm.chat", fake_chat)

    chat = client.post(
        "/api/chats",
        json={"title": "图片问答"},
        headers=user_headers,
    ).json()
    chat_id = chat["id"]

    first = client.post(
        f"/api/chats/{chat_id}/messages/multipart",
        data={"content": "帮我看看这张工资条"},
        files={"images": ("salary.png", b"fake-png-bytes", "image/png")},
        headers=user_headers,
    )
    assert first.status_code == 201
    assert captured[0]["history"] == []

    second = client.post(
        f"/api/chats/{chat_id}/messages/multipart",
        data={"content": "这张证据够吗？"},
        files={"images": ("evidence.png", b"fake-png-bytes", "image/png")},
        headers=user_headers,
    )
    assert second.status_code == 201
    assert captured[1]["history"] == [
        {"role": "user", "content": "帮我看看这张工资条"},
        {"role": "assistant", "content": "回复：帮我看看这张工资条"},
    ]
    assert captured[1]["question"] == "这张证据够吗？"
