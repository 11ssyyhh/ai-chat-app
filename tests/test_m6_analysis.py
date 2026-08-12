from conftest import register_user


def _create_case(client, headers, title="M6分析案件", skill_id="labor"):
    response = client.post(
        "/api/cases",
        json={"title": title, "skill_id": skill_id},
        headers=headers,
    )
    assert response.status_code == 201
    return response.json()


def test_strategy_report_generates_and_saves(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]
    client.put(
        f"/api/cases/{case_id}/lifecycle",
        json={"amount": "100000", "cause": "拖欠工资"},
        headers=user_headers,
    )

    response = client.post(f"/api/cases/{case_id}/analysis/strategy", headers=user_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["report_id"]
    assert data["saved"] is True
    assert data["win_probability"]["low"] <= data["win_probability"]["high"]
    assert data["paths"]
    assert data["compensation_estimate"]["标的额"] == 100000

    reports = client.get(f"/api/cases/{case_id}/analysis", headers=user_headers)
    assert reports.status_code == 200
    assert len(reports.json()["reports"]) == 1
    report = reports.json()["reports"][0]
    assert report["report_type"] == "strategy"

    detail = client.get(f"/api/cases/{case_id}/analysis/{report['id']}", headers=user_headers)
    assert detail.status_code == 200
    assert detail.json()["content"]["risk_level"]

    detail_case = client.get(f"/api/cases/{case_id}", headers=user_headers).json()
    assert any(item["action"] == "analysis_report_created" for item in detail_case["audits"])


def test_hearing_outline_and_summary_save(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]
    client.post(
        f"/api/cases/{case_id}/parties",
        json={"role": "原告", "name": "张三"},
        headers=user_headers,
    )

    outline = client.post(
        f"/api/cases/{case_id}/analysis/hearing-outline",
        headers=user_headers,
    )
    assert outline.status_code == 200
    assert outline.json()["report_id"]
    assert outline.json()["question_outline"]

    summary = client.post(
        f"/api/cases/{case_id}/analysis/hearing-summary",
        json={
            "hearing_date": "2026-08-12",
            "summary": "双方完成举证质证",
            "focus_points": ["工资标准", "加班事实"],
            "supplementary_opinions": ["补充提交考勤记录"],
            "judgment_prediction": "倾向支持工资请求",
        },
        headers=user_headers,
    )
    assert summary.status_code == 200
    data = summary.json()
    assert data["report_id"]
    assert data["focus_points"] == ["工资标准", "加班事实"]
    assert data["summary"] == "双方完成举证质证"


def test_post_judgment_and_opponent(client, user_headers):
    case = _create_case(client, user_headers)
    case_id = case["id"]

    post = client.post(
        f"/api/cases/{case_id}/analysis/post-judgment",
        json={
            "judgment_date": "2026-08-20",
            "result": "胜诉",
            "appeal_notes": "对方可能上诉",
        },
        headers=user_headers,
    )
    assert post.status_code == 200
    assert post.json()["report_id"]
    assert "上诉" in post.json()["appeal_analysis"]["可行性"]
    assert post.json()["execution_plan"]

    opponent = client.post(
        f"/api/cases/{case_id}/analysis/opponent",
        headers=user_headers,
    )
    assert opponent.status_code == 200
    assert opponent.json()["report_id"]
    assert opponent.json()["opponent_arguments"]
    assert opponent.json()["rebuttal_points"]


def test_analysis_tenant_isolation(client):
    user_a = register_user(client, "13800138050")
    user_b = register_user(client, "13800138051")
    headers_a = {"Authorization": f"Bearer {user_a['token']}"}
    headers_b = {"Authorization": f"Bearer {user_b['token']}"}

    case = _create_case(client, headers_a)
    case_id = case["id"]
    client.post(f"/api/cases/{case_id}/analysis/strategy", headers=headers_a)

    assert client.get(f"/api/cases/{case_id}/analysis", headers=headers_b).status_code == 404
    reports = client.get(f"/api/cases/{case_id}/analysis", headers=headers_a).json()["reports"]
    assert client.get(
        f"/api/cases/{case_id}/analysis/{reports[0]['id']}",
        headers=headers_b,
    ).status_code == 404
