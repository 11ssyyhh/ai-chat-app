from dataclasses import dataclass, field

from app.agents.china_law import ChinaLawAgent
from app.agents.team_agents import TEAM_AGENT_CATALOG


AGENT_CATALOG = [
    {
        "id": "orchestrator",
        "name": "法律问答编排员",
        "description": "识别用户维权场景，调度中国法律专员并汇总为可执行指引。",
    },
    {
        "id": "china-law",
        "name": "中国法律专员",
        "description": "覆盖劳动、婚姻、租房、交通、欠款五类个人维权场景。",
    },
    *TEAM_AGENT_CATALOG,
]


@dataclass
class AgentRun:
    final_answer: str
    trace: list[dict] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    risk_level: str = "低"

    def to_dict(self) -> dict:
        return {
            "final_answer": self.final_answer,
            "trace": self.trace,
            "citations": self.citations,
            "risk_level": self.risk_level,
        }


class OrchestratorAgent:
    def __init__(self):
        self.china_law = ChinaLawAgent()

    def run(self, question: str, context: dict | None = None) -> AgentRun:
        result = self.china_law.run(question, context)
        trace = [
            {
                "agent": result.agent_name,
                "summary": result.summary,
                "citations": result.citations,
                "risk_level": result.risk_level,
                "retrieved_sources": result.artifacts.get("retrieved_sources", []),
            }
        ]
        return AgentRun(
            final_answer=result.markdown,
            trace=trace,
            citations=result.citations,
            risk_level=result.risk_level,
        )
