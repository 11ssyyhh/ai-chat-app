from app.agents.core import AgentResult, BaseAgent
from app.legal_llm import chat


class ChinaLawAgent(BaseAgent):
    name = "中国法律专员"
    description = "围绕劳动纠纷、婚姻家事、租房、交通事故、欠款五类个人维权场景提供规则指引与引用校验。"

    def run(self, question: str, context: dict | None = None) -> AgentResult:
        history = (context or {}).get("history") or []
        answer = chat(history, question)
        return AgentResult(
            agent_name=self.name,
            summary=f"已按{answer.source}生成维权路径",
            markdown=answer.content,
            citations=answer.citations,
            risk_level=answer.risk_level,
            artifacts={
                "source": answer.source,
                "needs_human_review": answer.needs_human_review,
                "retrieved_sources": answer.retrieved_sources,
            },
        )
