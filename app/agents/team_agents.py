"""M7+ 智能客服：团队每个角色都能以 AI 智能体身份接收命令并协作。"""

from __future__ import annotations

from dataclasses import dataclass, field

from app.agents.core import AgentResult, BaseAgent
from app.legal_llm import chat


TEAM_AGENT_CATALOG = [
    {
        "id": "lead",
        "role": "主办律师",
        "name": "主办律师智能客服",
        "description": "理解用户命令、拆解任务、制定协作策略并做终审复核。",
        "icon": "scale",
        "tone": "teal",
        "capabilities": ["命令拆解", "任务分配", "终审复核"],
        "quick_commands": [
            "拆分这个命令并制定协作计划",
            "复核团队方案并给出终审意见",
            "判断当前命令的风险等级",
        ],
    },
    {
        "id": "associate",
        "role": "协办律师",
        "name": "协办律师智能客服",
        "description": "负责法律检索、法条核对、文书要点与论证结构。",
        "icon": "file-search",
        "tone": "blue",
        "capabilities": ["法条检索", "引用核对", "文书要点"],
        "quick_commands": [
            "检索劳动仲裁的法律依据",
            "起草劳动仲裁申请书要点",
            "核对法条引用是否可核验",
        ],
    },
    {
        "id": "assistant",
        "role": "助理",
        "name": "助理智能客服",
        "description": "整理事实、证据清单、待补信息与时间线。",
        "icon": "clipboard-list",
        "tone": "amber",
        "capabilities": ["事实梳理", "证据清单", "缺口识别"],
        "quick_commands": [
            "整理事实与证据清单",
            "列出还需要的待补信息",
            "梳理案件时间线",
        ],
    },
    {
        "id": "admin",
        "role": "行政",
        "name": "行政智能客服",
        "description": "负责程序排期、期限提醒、材料提交与归档安排。",
        "icon": "calendar-clock",
        "tone": "violet",
        "capabilities": ["程序排期", "期限提醒", "材料提交"],
        "quick_commands": [
            "安排仲裁申请提交计划",
            "列出近期期限提醒",
            "整理立案材料清单",
        ],
    },
    {
        "id": "expert",
        "role": "外部专家",
        "name": "外部专家智能客服",
        "description": "独立复核、风险评估、证据质证与胜诉预判。",
        "icon": "shield-check",
        "tone": "rose",
        "capabilities": ["独立复核", "风险评估", "质证预判"],
        "quick_commands": [
            "复核当前维权方案的风险",
            "评估胜诉可能性",
            "给出证据质证要点",
        ],
    },
]


ROLE_GUIDE = {
    "主办律师": "你是主办律师智能客服：先理解用户命令，明确目标和边界，拆解为可由协办律师、助理、行政、外部专家完成的步骤，最后复核汇总。",
    "协办律师": "你是协办律师智能客服：负责法律检索、法条核对、文书要点和论证结构，输出可供下一步使用的材料。",
    "助理": "你是助理智能客服：负责把命令中的事实、证据、缺口和时间线整理成清单，方便团队协作。",
    "行政": "你是行政智能客服：负责程序排期、期限提醒、提交材料、立案和归档等事务安排。",
    "外部专家": "你是外部专家智能客服：负责独立复核、风险评估、证据质证和胜诉预判，给出需要人工确认的要点。",
}


ROLE_DUTY = {
    "主办律师": "统一指挥、拆解命令、终审复核",
    "协办律师": "法律检索、法条核对、文书要点",
    "助理": "事实梳理、证据清单、待补信息",
    "行政": "程序排期、期限提醒、材料提交",
    "外部专家": "独立复核、风险评估、质证要点",
}


ROLE_RULE_TEMPLATES = {
    "主办律师": (
        "### 主办律师 · 任务拆解与终审\n\n"
        "**协作目标**：{question}\n\n"
        "**本环节**：确认目标与边界，拆解协作步骤，分配角色并复核结论。\n\n"
        "**终审意见**：以下结论为辅助信息，需人工复核后再使用。\n\n"
    ),
    "协办律师": (
        "### 协办律师 · 法律检索与文书要点\n\n"
        "**协作目标**：{question}\n\n"
        "**本环节**：围绕争议焦点检索法律依据，整理文书结构与证据要点。\n\n"
    ),
    "助理": (
        "### 助理 · 事实与证据清单\n\n"
        "**协作目标**：{question}\n\n"
        "**本环节**：把命令中的信息整理为事实、证据、待补信息与时间线。\n\n"
    ),
    "行政": (
        "### 行政 · 流程排期\n\n"
        "**协作目标**：{question}\n\n"
        "**本环节**：安排程序节点、期限提醒与材料提交计划。\n\n"
    ),
    "外部专家": (
        "### 外部专家 · 独立复核\n\n"
        "**协作目标**：{question}\n\n"
        "**本环节**：独立复核结论、评估风险并给出质证要点。\n\n"
    ),
}


LEGAL_KEYWORDS = [
    "法条",
    "法律",
    "仲裁",
    "起诉",
    "诉讼",
    "文书",
    "合同",
    "协议",
    "工资",
    "欠款",
    "纠纷",
    "维权",
    "赔偿",
    "责任",
    "争议",
]
ASSISTANT_KEYWORDS = ["证据", "材料", "清单", "事实", "整理", "收集", "时间线", "补充"]
ADMIN_KEYWORDS = ["提交", "安排", "期限", "立案", "流程", "归档", "通知", "联系", "预约", "排期"]
EXPERT_KEYWORDS = ["风险", "评估", "复核", "专家", "鉴定", "胜诉", "分析", "质证", "疑难", "预判"]


def _unique(items: list[str]) -> list[str]:
    return list(dict.fromkeys(items))


def _max_risk(levels: list[str]) -> str:
    ordered = ["低", "中", "高"]
    current = "低"
    for level in levels:
        if level in ordered and ordered.index(level) > ordered.index(current):
            current = level
    return current


def parse_command(command: str) -> list[dict]:
    """把自然语言命令拆解为按角色协作的步骤。"""
    steps = [
        {
            "role": "主办律师",
            "instruction": "理解命令、确认目标与边界、制定协作策略并终审",
            "reason": "统一指挥",
        }
    ]
    if any(keyword in command for keyword in LEGAL_KEYWORDS):
        steps.append(
            {
                "role": "协办律师",
                "instruction": "检索法律依据、核对引用并整理文书要点",
                "reason": "法律专业环节",
            }
        )
    if any(keyword in command for keyword in ASSISTANT_KEYWORDS):
        steps.append(
            {
                "role": "助理",
                "instruction": "整理事实、证据、待补信息与时间线",
                "reason": "信息结构化",
            }
        )
    if any(keyword in command for keyword in ADMIN_KEYWORDS):
        steps.append(
            {
                "role": "行政",
                "instruction": "安排程序排期、期限提醒与材料提交",
                "reason": "流程事务",
            }
        )
    if any(keyword in command for keyword in EXPERT_KEYWORDS):
        steps.append(
            {
                "role": "外部专家",
                "instruction": "独立复核、风险评估并给出质证与专家意见",
                "reason": "独立复核",
            }
        )
    if len(steps) == 1:
        steps.append(
            {
                "role": "协办律师",
                "instruction": "给出法律依据与行动方案",
                "reason": "基础法律分析",
            }
        )
        steps.append(
            {
                "role": "助理",
                "instruction": "整理事实、证据与待补信息",
                "reason": "信息结构化",
            }
        )
    return steps


@dataclass
class TeamAgentRun:
    final_answer: str
    trace: list[dict] = field(default_factory=list)
    citations: list[str] = field(default_factory=list)
    risk_level: str = "低"
    artifacts: dict = field(default_factory=dict)
    plan: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "final_answer": self.final_answer,
            "trace": self.trace,
            "citations": self.citations,
            "risk_level": self.risk_level,
            "artifacts": self.artifacts,
            "plan": self.plan,
        }


class TeamRoleAgent(BaseAgent):
    def __init__(self, role: str, member: dict | None = None):
        self.role = role
        self.member = member or {}
        self.name = f"{self.member.get('name') or role}智能客服"
        self.description = next(
            (item["description"] for item in TEAM_AGENT_CATALOG if item["role"] == role),
            f"{role}智能客服",
        )

    def _rule_frame(self, question: str, content: str) -> str:
        template = ROLE_RULE_TEMPLATES.get(self.role)
        if template:
            return template.format(question=question) + content
        return "\n".join(
            [
                f"### {self.name} · {self.role}职责",
                ROLE_DUTY.get(self.role, "协作执行"),
                "",
                content,
            ]
        )

    def _artifacts(self, question: str, content: str) -> dict:
        short = question.strip()[:40] or "协作任务"
        artifacts = {
            "tasks": [
                {
                    "title": f"{self.role}：{short}",
                    "description": f"{self.name}负责：{ROLE_DUTY.get(self.role, '协作执行')}",
                    "priority": "normal",
                    "assignee_role": self.role,
                }
            ]
        }
        if self.role == "协办律师" and any(
            keyword in question for keyword in ["知识库", "沉淀", "存档"]
        ):
            artifacts["knowledge"] = {
                "title": f"{short} 办案要点",
                "category": "办案指引",
                "content": content,
                "tags": ["智能协作", "协办律师"],
            }
        return artifacts

    def run(self, question: str, context: dict | None = None) -> AgentResult:
        context = context or {}
        prior = context.get("prior") or []
        prior_text = "\n".join(
            f"- {item.get('agent')}：{item.get('summary')}" for item in prior[-6:]
        ) or "尚未开始"
        prompt = "\n".join(
            [
                ROLE_GUIDE.get(self.role, ""),
                "",
                f"用户命令：{question}",
                "",
                f"团队已完成：\n{prior_text}",
                "",
                f"请以{self.name}身份完成本环节并输出可执行结论。",
            ]
        )
        answer = chat([], prompt)
        content = answer.content
        if answer.source == "rules":
            content = self._rule_frame(question, content)
        artifacts = self._artifacts(question, content)
        return AgentResult(
            agent_name=self.name,
            summary=f"已按{answer.source}完成{self.role}环节：{ROLE_DUTY.get(self.role)}",
            markdown=content,
            citations=answer.citations,
            risk_level=answer.risk_level,
            artifacts={"role": self.role, **artifacts},
        )


class TeamOrchestratorAgent:
    def __init__(self):
        self.role_agents = {
            item["role"]: TeamRoleAgent(role=item["role"]) for item in TEAM_AGENT_CATALOG
        }

    def _member_for_role(self, members: list[dict] | None, role: str) -> dict | None:
        for member in members or []:
            if member.get("role") == role:
                return member
        return None

    def _compose_final(self, command: str, trace: list[dict], plan: list[dict]) -> str:
        title = command.strip()[:50] or "协作任务"
        lines = [f"# 智能协作结果：{title}", "", "## 协作分工"]
        for step in plan:
            lines.append(f"- {step['role']}：{step['instruction']}")
        lines.extend(["", "## 各角色成果"])
        for item in trace:
            lines.extend(
                [
                    f"### {item['agent']}（{item['role']}）",
                    item.get("markdown", ""),
                    "",
                ]
            )
        lines.extend(
            [
                "---",
                "> 以上内容由团队成员智能客服协作生成，仅供流程参考，不构成正式法律意见；高风险或未核验引用需人工复核。",
            ]
        )
        return "\n".join(lines)

    def run(self, command: str, context: dict | None = None) -> TeamAgentRun:
        context = context or {}
        members = context.get("members") or []
        plan = parse_command(command)
        trace: list[dict] = []
        tasks: list[dict] = []
        knowledge: list[dict] = []
        citations: list[str] = []
        prior: list[dict] = []
        for step in plan:
            member = self._member_for_role(members, step["role"])
            agent = TeamRoleAgent(role=step["role"], member=member)
            step_context = dict(context)
            step_context["prior"] = prior
            result = agent.run(command, step_context)
            trace.append(
                {
                    "agent": result.agent_name,
                    "role": step["role"],
                    "summary": result.summary,
                    "markdown": result.markdown,
                    "citations": result.citations,
                    "risk_level": result.risk_level,
                }
            )
            citations.extend(result.citations)
            artifacts = result.artifacts or {}
            tasks.extend(artifacts.get("tasks", []))
            if artifacts.get("knowledge"):
                knowledge.append(artifacts["knowledge"])
            prior.append({"agent": result.agent_name, "summary": result.summary})
        risk_level = _max_risk([item["risk_level"] for item in trace]) if trace else "低"
        return TeamAgentRun(
            final_answer=self._compose_final(command, trace, plan),
            trace=trace,
            citations=_unique(citations),
            risk_level=risk_level,
            artifacts={"tasks": tasks, "knowledge": knowledge},
            plan=plan,
        )
