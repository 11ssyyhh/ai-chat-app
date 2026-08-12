def _create_case(client, headers):
    response = client.post(
        "/api/cases",
        json={
            "title": "多模态测试案件",
            "skill_id": "labor",
            "stage": "描述中",
        },
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def _create_evidence(client, headers, case_id):
    response = client.post(
        f"/api/cases/{case_id}/evidence",
        json={"name": "语音记录", "category": "沟通记录"},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_vision_analyze_api_disabled(client):
    response = client.post(
        "/api/multimodal/vision/analyze",
        files={"file": ("evidence.png", b"fake-image-bytes", "image/png")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "disabled"
    assert "视觉模块未启用" in payload["summary"]


def test_audio_transcribe_api_disabled(client):
    response = client.post(
        "/api/multimodal/audio/transcribe",
        files={"file": ("record.mp3", b"fake-audio-bytes", "audio/mpeg")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["source"] == "disabled"
    assert "听觉模块未启用" in payload["text"]


def test_tts_api_disabled(client):
    response = client.post(
        "/api/multimodal/tts",
        json={"text": "你好"},
    )
    assert response.status_code == 400
    assert "语音合成未启用" in response.json()["detail"]


def test_multimodal_status(client):
    response = client.get("/api/multimodal/status")
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) >= {"vision", "audio", "tts"}
    assert isinstance(payload["vision"], bool)
    assert isinstance(payload["audio"], bool)
    assert isinstance(payload["tts"], bool)


def test_vision_analyze_rejects_audio(client):
    response = client.post(
        "/api/multimodal/vision/analyze",
        files={"file": ("record.mp3", b"fake-audio-bytes", "audio/mpeg")},
    )
    assert response.status_code == 400


def test_audio_transcribe_rejects_image(client):
    response = client.post(
        "/api/multimodal/audio/transcribe",
        files={"file": ("evidence.png", b"fake-image-bytes", "image/png")},
    )
    assert response.status_code == 400


def test_evidence_upload_audio_appends_transcription(client, user_headers):
    case = _create_case(client, user_headers)
    evidence = _create_evidence(client, user_headers, case["id"])
    response = client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/file",
        headers=user_headers,
        files={"file": ("record.mp3", b"fake-audio-bytes", "audio/mpeg")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "【AI 语音转写】" in payload["note"]
    assert "听觉模块未启用" in payload["note"]


def test_evidence_upload_image_appends_vision(client, user_headers):
    case = _create_case(client, user_headers)
    evidence = _create_evidence(client, user_headers, case["id"])
    response = client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/file",
        headers=user_headers,
        files={"file": ("evidence.png", b"fake-image-bytes", "image/png")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert "【AI 视觉分析】" in payload["note"]
    assert "视觉模块未启用" in payload["note"]


def test_evidence_analyze_endpoint(client, user_headers):
    case = _create_case(client, user_headers)
    evidence = _create_evidence(client, user_headers, case["id"])
    client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/file",
        headers=user_headers,
        files={"file": ("record.mp3", b"fake-audio-bytes", "audio/mpeg")},
    )
    response = client.post(
        f"/api/cases/{case['id']}/evidence/{evidence['id']}/analyze",
        headers=user_headers,
    )
    assert response.status_code == 200
    assert "【AI 语音转写】" in response.json()["note"]
