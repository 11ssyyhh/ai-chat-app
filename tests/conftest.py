import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

_TEST_ROOT = Path(tempfile.mkdtemp(prefix="my-legal-tests-"))
os.environ["MY_LEGAL_DB"] = str(_TEST_ROOT / "test.db")
os.environ["MY_LEGAL_DATABASE_URL"] = ""
os.environ["MY_LEGAL_JWT_SECRET"] = "test-secret-0123456789abcdef0123456789abcdef"
os.environ["MY_LEGAL_OTP_DEBUG"] = "true"
os.environ["MY_LEGAL_OTP_COOLDOWN_SECONDS"] = "0"
os.environ["QIANWEN_LLM_ENABLED"] = "false"
os.environ["QIANWEN_LLM_API_KEY"] = ""

from app.main import app  # noqa: E402
from app import storage  # noqa: E402


def register_user(client, phone="13800138000"):
    code_resp = client.post("/api/auth/code", json={"phone": phone})
    assert code_resp.status_code == 200
    code = code_resp.json()["debug_code"]
    verify_resp = client.post("/api/auth/verify", json={"phone": phone, "code": code})
    assert verify_resp.status_code == 200
    return verify_resp.json()


@pytest.fixture()
def client(tmp_path):
    os.environ["MY_LEGAL_DB"] = str(tmp_path / "test.db")
    os.environ["MY_LEGAL_DATABASE_URL"] = ""
    storage.init_db()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def user_headers(client):
    data = register_user(client)
    return {"Authorization": f"Bearer {data['token']}"}
