from conftest import register_user


def test_code_and_verify_creates_user(client):
    resp = client.post("/api/auth/code", json={"phone": "13800138001"})
    assert resp.status_code == 200
    assert "debug_code" in resp.json()

    verify = client.post(
        "/api/auth/verify",
        json={"phone": "13800138001", "code": resp.json()["debug_code"]},
    )
    assert verify.status_code == 200
    data = verify.json()
    assert data["token"]
    assert data["user"]["phone"] == "138****8001"
    assert data["trust_level"] == "实名"

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['token']}"})
    assert me.status_code == 200
    assert me.json()["user"]["id"] == data["user"]["id"]


def test_wrong_code_rejected(client):
    client.post("/api/auth/code", json={"phone": "13800138002"})
    verify = client.post(
        "/api/auth/verify",
        json={"phone": "13800138002", "code": "000000"},
    )
    assert verify.status_code == 400


def test_same_phone_returns_same_user(client):
    first = register_user(client, "13800138003")
    second = register_user(client, "13800138003")
    assert first["user"]["id"] == second["user"]["id"]


def test_guest_can_chat_but_not_cases(client):
    guest = client.post("/api/auth/guest").json()
    headers = {"Authorization": f"Bearer {guest['token']}"}

    chat = client.post("/api/chats", json={"title": "访客会话"}, headers=headers)
    assert chat.status_code == 201

    cases = client.get("/api/cases", headers=headers)
    assert cases.status_code == 403


def test_protected_routes_require_auth(client):
    assert client.get("/api/chats").status_code == 401
    assert client.get("/api/cases").status_code == 401


def test_phone_login_without_code(client):
    first = client.post("/api/auth/phone-login", json={"phone": "13800138004"})
    assert first.status_code == 200
    data = first.json()
    assert data["token"]
    assert data["user"]["phone"] == "138****8004"

    second = client.post("/api/auth/phone-login", json={"phone": "13800138004"})
    assert second.status_code == 200
    assert second.json()["user"]["id"] == data["user"]["id"]

    me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {data['token']}"})
    assert me.status_code == 200


def test_phone_login_rejects_invalid_phone(client):
    resp = client.post("/api/auth/phone-login", json={"phone": "12345"})
    assert resp.status_code == 400
