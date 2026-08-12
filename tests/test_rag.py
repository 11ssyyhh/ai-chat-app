from app import rag
from app.legal_llm import chat, chat_stream, execute_tool


def test_retrieve_labor_query_returns_chunks():
    chunks = rag.retrieve("公司拖欠工资，没有签劳动合同", top_k=3)
    assert chunks
    joined = " ".join(
        chunk["title"] + chunk["content"] + chunk.get("law", "") for chunk in chunks
    )
    assert "劳动" in joined
    assert all(chunk["score"] >= 0 for chunk in chunks)


def test_retrieve_api(client):
    response = client.post(
        "/api/legal/retrieve",
        json={"query": "房东不退押金", "top_k": 2},
    )
    assert response.status_code == 200
    chunks = response.json()["chunks"]
    assert chunks
    assert all("score" in chunk for chunk in chunks)


def test_chat_rules_fallback_has_retrieved_sources():
    answer = chat([], "公司拖欠我两个月工资，我该怎么办？")
    assert answer.source == "rules"
    assert answer.retrieved_sources


def test_execute_tool_detect_skill():
    result = execute_tool("detect_skill", {"question": "房东不退押金"})
    assert result["skill_id"] == "rental"


def test_execute_tool_retrieve_law():
    result = execute_tool("retrieve_law", {"query": "加班费", "top_k": 2})
    assert result["chunks"]


def test_legal_ask_stream_rules_fallback(client):
    response = client.post(
        "/api/legal/ask/stream",
        json={"history": [], "question": "房东不退押金怎么办？"},
    )
    assert response.status_code == 200
    text = response.text
    assert "data:" in text
    assert '"type":"delta"' in text
    assert '"type":"done"' in text


def test_chat_stream_persists_messages(client, user_headers):
    chat_resp = client.post(
        "/api/chats",
        headers=user_headers,
        json={"title": "流式测试"},
    )
    chat_id = chat_resp.json()["id"]
    response = client.post(
        f"/api/chats/{chat_id}/messages/stream",
        headers=user_headers,
        json={"content": "房东不退押金怎么办？"},
    )
    assert response.status_code == 200
    assert '"type":"done"' in response.text
    messages = client.get(
        f"/api/chats/{chat_id}/messages",
        headers=user_headers,
    ).json()["messages"]
    assert len(messages) == 2
