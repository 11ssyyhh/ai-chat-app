from conftest import register_user


def test_user_b_cannot_access_user_a_data(client):
    user_a = register_user(client, "13800138010")
    user_b = register_user(client, "13800138011")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    case = client.post(
        "/api/cases",
        json={"title": "A 案件"},
        headers=headers_a,
    ).json()
    chat = client.post(
        "/api/chats",
        json={"title": "A 会话"},
        headers=headers_a,
    ).json()

    assert client.get(f"/api/cases/{case['id']}", headers=headers_b).status_code == 404
    assert (
        client.get(f"/api/chats/{chat['id']}/messages", headers=headers_b).status_code
        == 404
    )
    assert client.get("/api/cases", headers=headers_b).json()["cases"] == []
