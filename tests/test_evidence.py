from pathlib import Path

from conftest import register_user


REPO_ROOT = Path(__file__).resolve().parents[1]


def _create_case(client, headers, title="evidence case"):
    resp = client.post(
        "/api/cases",
        json={"title": title, "skill_id": "labor"},
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()


def _create_evidence(client, case_id, headers):
    resp = client.post(
        f"/api/cases/{case_id}/evidence",
        json={
            "name": "contract",
            "category": "document",
            "required": True,
            "note": "original",
        },
        headers=headers,
    )
    assert resp.status_code == 201
    return resp.json()


def test_evidence_crud_upload_export_and_delete(client, user_headers):
    case = _create_case(client, user_headers)
    created = _create_evidence(client, case["id"], user_headers)
    evidence_id = created["id"]

    assert created["status"] == "pending"
    assert created["required"] is True
    assert created["note"] == "original"

    listing = client.get(
        f"/api/cases/{case['id']}/evidence",
        headers=user_headers,
    )
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()["evidence"]] == [evidence_id]

    updated = client.put(
        f"/api/cases/{case['id']}/evidence/{evidence_id}",
        json={"note": "revised", "required": False},
        headers=user_headers,
    )
    assert updated.status_code == 200
    assert updated.json()["note"] == "revised"
    assert updated.json()["required"] is False

    upload = client.post(
        f"/api/cases/{case['id']}/evidence/{evidence_id}/file",
        files={"file": ("scan.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=user_headers,
    )
    assert upload.status_code == 200
    uploaded = upload.json()
    assert uploaded["status"] == "uploaded"
    assert uploaded["file_name"] == "scan.pdf"
    assert uploaded["file_path"].startswith("data/uploads/")
    saved_file = REPO_ROOT / uploaded["file_path"]
    assert saved_file.is_file()

    exported = client.post(
        f"/api/cases/{case['id']}/evidence/export",
        headers=user_headers,
    )
    assert exported.status_code == 200
    content = exported.json()["content"]
    assert "1." in content
    assert "contract" in content

    deleted = client.delete(
        f"/api/cases/{case['id']}/evidence/{evidence_id}",
        headers=user_headers,
    )
    assert deleted.status_code == 204
    assert not saved_file.exists()
    assert client.get(
        f"/api/cases/{case['id']}/evidence",
        headers=user_headers,
    ).json()["evidence"] == []


def test_evidence_upload_rejects_executable(client, user_headers):
    case = _create_case(client, user_headers)
    evidence = _create_evidence(client, case["id"], user_headers)

    resp = client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/file",
        files={"file": ("malware.exe", b"MZ", "application/octet-stream")},
        headers=user_headers,
    )
    assert resp.status_code == 400
    listing = client.get(
        f"/api/cases/{case['id']}/evidence",
        headers=user_headers,
    ).json()["evidence"]
    assert listing[0]["status"] == "pending"


def test_other_user_cannot_access_evidence(client):
    user_a = register_user(client, "13800138010")
    user_b = register_user(client, "13800138011")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    case = _create_case(client, headers_a, title="A evidence case")
    evidence = _create_evidence(client, case["id"], headers_a)

    assert client.get(
        f"/api/cases/{case['id']}/evidence",
        headers=headers_b,
    ).status_code == 404
    assert client.put(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}",
        json={"note": "blocked"},
        headers=headers_b,
    ).status_code == 404
    assert client.delete(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}",
        headers=headers_b,
    ).status_code == 404
    assert client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/file",
        files={"file": ("scan.pdf", b"%PDF-1.4 fake", "application/pdf")},
        headers=headers_b,
    ).status_code == 404
    assert client.post(
        f"/api/cases/{case['id']}/evidence/export",
        headers=headers_b,
    ).status_code == 404
