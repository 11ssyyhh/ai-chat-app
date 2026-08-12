from datetime import datetime, timedelta, timezone

from conftest import register_user


def _create_case(client, headers, title="全周期案件", skill_id="labor"):
    response = client.post(
        "/api/cases",
        json={"title": title, "skill_id": skill_id},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def _iso(days: int) -> str:
    return (datetime.now(timezone.utc) + timedelta(days=days)).isoformat(timespec="seconds")


def test_lifecycle_profile_and_stage_advance(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    lifecycle = client.get(f"/api/cases/{case_id}/lifecycle", headers=user_headers)
    assert lifecycle.status_code == 200
    data = lifecycle.json()
    assert data["current_stage"] == "接待"
    assert data["stages"][-1] == "归档"
    assert data["parties"] == []
    assert data["closure"] is None

    updated = client.put(
        f"/api/cases/{case_id}/lifecycle",
        json={
            "cause": "劳动合同纠纷",
            "amount": "50000",
            "jurisdiction": "北京市朝阳区劳动人事争议仲裁委员会",
            "assigned_lawyer": "王律师",
        },
        headers=user_headers,
    )
    assert updated.status_code == 200
    profile = updated.json()["profile"]
    assert profile["cause"] == "劳动合同纠纷"
    assert profile["amount"] == "50000"
    assert profile["assigned_lawyer"] == "王律师"

    advanced = client.post(
        f"/api/cases/{case_id}/lifecycle/advance",
        headers=user_headers,
    )
    assert advanced.status_code == 200
    assert advanced.json()["current_stage"] == "委托"

    detail = client.get(f"/api/cases/{case_id}", headers=user_headers).json()
    assert any(item["action"] == "lifecycle_advanced" for item in detail["audits"])


def test_deadlines_countdown_and_complete(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    urgent = client.post(
        f"/api/cases/{case_id}/deadlines",
        json={
            "deadline_type": "举证期限",
            "title": "提交证据清单",
            "due_at": _iso(2),
        },
        headers=user_headers,
    )
    assert urgent.status_code == 201
    assert urgent.json()["kind"] == "urgent"

    overdue = client.post(
        f"/api/cases/{case_id}/deadlines",
        json={
            "deadline_type": "上诉期限",
            "title": "提起上诉",
            "due_at": _iso(-1),
        },
        headers=user_headers,
    )
    assert overdue.status_code == 201
    assert overdue.json()["kind"] == "overdue"

    lifecycle = client.get(f"/api/cases/{case_id}/lifecycle", headers=user_headers).json()
    assert len(lifecycle["deadlines"]) == 2
    kinds = {item["kind"] for item in lifecycle["deadlines"]}
    assert {"urgent", "overdue"} <= kinds
    assert any(task["source"] == "deadline" for task in lifecycle["tasks"])

    completed = client.post(
        f"/api/cases/{case_id}/deadlines/{urgent.json()['id']}/complete",
        headers=user_headers,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "done"


def test_milestones_add_and_complete(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    created = client.post(
        f"/api/cases/{case_id}/milestones",
        json={
            "milestone_type": "开庭",
            "title": "第一次开庭",
            "due_at": _iso(10),
            "note": "携带证据原件",
        },
        headers=user_headers,
    )
    assert created.status_code == 201
    milestone_id = created.json()["id"]

    completed = client.post(
        f"/api/cases/{case_id}/milestones/{milestone_id}/complete",
        headers=user_headers,
    )
    assert completed.status_code == 200
    assert completed.json()["status"] == "done"


def test_closure_archives_case_and_updates_stats(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    closed = client.post(
        f"/api/cases/{case_id}/closure",
        json={
            "result": "胜诉",
            "report": "法院支持全部诉请。",
            "archived_checklist": ["卷宗已归档", "结案报告已上传"],
        },
        headers=user_headers,
    )
    assert closed.status_code == 201
    assert closed.json()["closure"]["result"] == "胜诉"

    detail = client.get(f"/api/cases/{case_id}", headers=user_headers).json()
    assert detail["status"] == "archived"
    assert detail["lifecycle_stage"] == "归档"

    lifecycle = client.get(f"/api/cases/{case_id}/lifecycle", headers=user_headers).json()
    assert lifecycle["current_stage"] == "归档"
    assert lifecycle["closure"]["result"] == "胜诉"

    duplicate = client.post(
        f"/api/cases/{case_id}/closure",
        json={"result": "调解"},
        headers=user_headers,
    )
    assert duplicate.status_code == 409

    stats = client.get("/api/cases/lifecycle-stats", headers=user_headers)
    assert stats.status_code == 200
    assert stats.json()["by_result"].get("胜诉") == 1
    assert stats.json()["by_stage"].get("归档") == 1


def test_conflict_detection_blocks_and_confirm(client, user_headers):
    case_a = _create_case(client, user_headers, title="A 诉张三")
    case_b = _create_case(client, user_headers, title="B 诉张三")

    first = client.post(
        f"/api/cases/{case_a['id']}/parties",
        json={"role": "原告", "name": "李四", "contact": "13800000001"},
        headers=user_headers,
    )
    assert first.status_code == 201

    blocked = client.post(
        f"/api/cases/{case_b['id']}/parties",
        json={"role": "被告", "name": "李四"},
        headers=user_headers,
    )
    assert blocked.status_code == 409
    assert blocked.json()["detail"]["conflicts"][0]["case_title"] == "A 诉张三"

    confirmed = client.post(
        f"/api/cases/{case_b['id']}/parties",
        json={"role": "被告", "name": "李四", "confirm_conflict": True},
        headers=user_headers,
    )
    assert confirmed.status_code == 201
    assert confirmed.json()["confirmed"] is True

    check = client.post(
        f"/api/cases/{case_b['id']}/conflict-check",
        json={"role": "被告", "name": "李四"},
        headers=user_headers,
    )
    assert check.status_code == 200
    assert check.json()["conflicts"]


def test_lifecycle_tenant_isolation(client):
    user_a = register_user(client, "13800138040")
    user_b = register_user(client, "13800138041")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    case = _create_case(client, headers_a)

    assert client.get(f"/api/cases/{case['id']}/lifecycle", headers=headers_b).status_code == 404
    assert client.post(
        f"/api/cases/{case['id']}/parties",
        json={"role": "原告", "name": "外人"},
        headers=headers_b,
    ).status_code == 404
    assert client.post(
        f"/api/cases/{case['id']}/deadlines",
        json={"deadline_type": "其他", "title": "x", "due_at": _iso(1)},
        headers=headers_b,
    ).status_code == 404


def test_evidence_analysis_reports_gaps_and_timeline(client, user_headers):
    case = _create_case(client, user_headers, skill_id="labor")
    case_id = case["id"]

    for name, category, required in (
        ("劳动合同", "合同文件", True),
        ("银行流水", "工资流水", False),
        ("沟通记录", "沟通记录", False),
    ):
        response = client.post(
            f"/api/cases/{case_id}/evidence",
            json={"name": name, "category": category, "required": required},
            headers=user_headers,
        )
        assert response.status_code == 201

    analysis = client.post(
        f"/api/cases/{case_id}/evidence/analysis",
        headers=user_headers,
    )
    assert analysis.status_code == 200
    data = analysis.json()
    assert data["needs_human_review"] is True
    assert len(data["timeline"]) == 3
    assert {item["category"] for item in data["missing"]} == {"考勤记录", "社保记录"}
    assert any(item["name"] == "劳动合同" for item in data["weaknesses"])
    assert "真实性" in data["cross_examination"]
    assert "关联性" in data["cross_examination"]


def test_document_proofread_finds_typos_and_party_gaps(client, user_headers):
    case = _create_case(client, user_headers, skill_id="labor")
    case_id = case["id"]
    created = client.post(
        f"/api/cases/{case_id}/documents",
        json={
            "doc_type": "劳动仲裁申请书",
            "intake": {"employer": "某公司", "has_contract": True},
        },
        headers=user_headers,
    )
    assert created.status_code == 201
    document_id = created.json()["id"]

    content = (
        "申请人张三诉被申请人某公司。\n"
        "请求支付欠付工资 1,2345 元。\n"
        "依据《劳动法》相关规定，证剧清单见附件。"
    )
    updated = client.put(
        f"/api/cases/{case_id}/documents/{document_id}",
        json={"content": content},
        headers=user_headers,
    )
    assert updated.status_code == 200

    proofread = client.post(
        f"/api/cases/{case_id}/documents/{document_id}/proofread",
        headers=user_headers,
    )
    assert proofread.status_code == 200
    data = proofread.json()
    assert data["source"] == "rules"
    types = {issue["type"] for issue in data["issues"]}
    assert "typo" in types
    assert "amount" in types
    assert "party" in types
    assert data["summary"]["error"] >= 2
