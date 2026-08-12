from app.agents.team_agents import TeamOrchestratorAgent, parse_command


def test_parse_command_assigns_collaboration_roles():
    plan = parse_command("客户被拖欠工资，整理证据并起草劳动仲裁申请书，安排下周提交")
    roles = [step["role"] for step in plan]
    assert roles[0] == "主办律师"
    assert "协办律师" in roles
    assert "助理" in roles
    assert "行政" in roles


def test_team_orchestrator_runs_offline_with_trace():
    run = TeamOrchestratorAgent().run("欠款3万元如何追讨")
    assert run.final_answer
    assert len(run.trace) >= 2
    assert all(item["agent"].endswith("智能客服") for item in run.trace)
    assert run.risk_level in {"低", "中", "高"}
    assert run.artifacts.get("tasks")


def test_team_agents_run_api_persists_tasks_and_knowledge(client, user_headers):
    response = client.post(
        "/api/team/agents/run",
        json={
            "command": "把劳动仲裁维权方案录入知识库并创建任务",
            "persist": True,
        },
        headers=user_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["run"]["final_answer"]
    assert data["run"]["trace"]
    assert data["persisted"]["tasks"]
    assert data["persisted"]["knowledge_articles"]

    tasks = client.get("/api/team/tasks", headers=user_headers).json()["tasks"]
    assert tasks
    articles = client.get("/api/team/knowledge", headers=user_headers).json()["articles"]
    assert articles


def test_single_team_agent_run(client, user_headers):
    response = client.post(
        "/api/team/agents/assistant/run",
        json={"command": "整理证据清单", "persist": False},
        headers=user_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["run"]["trace"][0]["role"] == "助理"
    assert data["persisted"]["tasks"] == []


def test_single_team_agent_persists_knowledge(client, user_headers):
    response = client.post(
        "/api/team/agents/associate/run",
        json={"command": "把劳动仲裁维权要点录入知识库", "persist": True},
        headers=user_headers,
    )
    assert response.status_code == 200
    data = response.json()
    assert data["persisted"]["knowledge_articles"]


def test_team_agent_catalog_has_role_capabilities(client, user_headers):
    data = client.get("/api/team/agents", headers=user_headers).json()
    assert len(data["agents"]) == 5
    assert all(
        agent.get("capabilities") and agent.get("quick_commands")
        for agent in data["agents"]
    )


def test_team_agents_require_login(client):
    response = client.post("/api/team/agents/run", json={"command": "测试"})
    assert response.status_code == 401
