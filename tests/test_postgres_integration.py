import os

import pytest
from fastapi.testclient import TestClient


PG_URL = os.environ.get("MY_LEGAL_PG_TEST_URL", "")


@pytest.mark.skipif(not PG_URL, reason="MY_LEGAL_DATABASE_URL 未设置")
def test_postgres_full_flow():
    os.environ["MY_LEGAL_DATABASE_URL"] = PG_URL
    os.environ["MY_LEGAL_DB"] = "unused-for-postgres"
    os.environ["MY_LEGAL_JWT_SECRET"] = "pg-integration-secret-0123456789abcdef0123456789abcdef"
    os.environ["MY_LEGAL_OTP_DEBUG"] = "true"
    os.environ["MY_LEGAL_OTP_COOLDOWN_SECONDS"] = "0"

    from app import storage
    from app.main import app

    engine = storage.get_engine()
    storage.metadata.drop_all(engine)
    storage.metadata.create_all(engine)

    with TestClient(app) as client:
        phone = "13800139000"
        code_resp = client.post("/api/auth/code", json={"phone": phone})
        assert code_resp.status_code == 200
        auth = client.post(
            "/api/auth/verify",
            json={"phone": phone, "code": code_resp.json()["debug_code"]},
        ).json()
        headers = {"Authorization": f"Bearer {auth['token']}"}

        case = client.post(
            "/api/cases",
            json={"title": "PG 案件", "skill_id": "labor"},
            headers=headers,
        ).json()
        assert case["id"]

        chat = client.post(
            "/api/chats",
            json={"title": "PG 会话"},
            headers=headers,
        ).json()
        reply = client.post(
            f"/api/chats/{chat['id']}/messages",
            json={"content": "公司拖欠我两个月工资怎么办？", "case_id": case["id"]},
            headers=headers,
        )
        assert reply.status_code == 201
        assert reply.json()["case_summary"]["facts"]

        evidence = client.post(
            f"/api/cases/{case['id']}/evidence",
            json={"name": "工资流水", "category": "收入证明", "required": True},
            headers=headers,
        )
        assert evidence.status_code == 201
        assert client.get(
            f"/api/cases/{case['id']}/evidence",
            headers=headers,
        ).json()["evidence"]

        skills = client.get("/api/skills", headers=headers).json()["skills"]
        assert len(skills) == 5
        assert client.put(
            "/api/skills/debt",
            json={"enabled": False},
            headers=headers,
        ).json()["enabled"] is False
        assert client.put(
            "/api/skills/debt",
            json={"enabled": True},
            headers=headers,
        ).json()["enabled"] is True

        draft = client.post(
            f"/api/cases/{case['id']}/documents",
            json={
                "doc_type": "劳动仲裁申请书",
                "intake": {"employer": "PG 公司", "has_contract": True},
            },
            headers=headers,
        )
        assert draft.status_code == 201
        assert draft.json()["status"] == "pending_review"
        assert client.post(
            f"/api/cases/{case['id']}/documents/{draft.json()['id']}/review",
            json={"decision": "approved", "feedback": "PG 复核通过"},
            headers=headers,
        ).json()["status"] == "approved"

        progress = client.get(
            f"/api/cases/{case['id']}/progress",
            headers=headers,
        ).json()
        assert progress["nodes"]
        assert client.post(
            f"/api/cases/{case['id']}/progress/{progress['nodes'][0]['id']}/complete",
            headers=headers,
        ).json()["progress"] > 0

        ticket = client.post(
            "/api/support/tickets",
            json={"subject": "PG 兜底", "description": "需要人工处理"},
            headers=headers,
        )
        assert ticket.status_code == 201
        assert client.post(
            "/api/feedback",
            json={"target_type": "support", "target_id": ticket.json()["id"], "rating": 4},
            headers=headers,
        ).json()["rating"] == 4
        report = client.get("/api/audit/report", headers=headers).json()
        assert report["feedback"]["count"] == 1

        print("postgres full flow ok")
