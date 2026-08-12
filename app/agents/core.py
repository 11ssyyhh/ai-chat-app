from dataclasses import dataclass, field


@dataclass
class AgentResult:
    agent_name: str
    summary: str
    markdown: str
    citations: list[str] = field(default_factory=list)
    risk_level: str = "低"
    artifacts: dict = field(default_factory=dict)


class BaseAgent:
    name = "基础 Agent"
    description = "基础能力"

    def run(self, question: str, context: dict | None = None) -> AgentResult:
        raise NotImplementedError
