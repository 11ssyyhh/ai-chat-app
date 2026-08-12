"""AI legal assistant minimal chain: chat -> case summary -> document draft.

Uses the Qwen OpenAI-compatible endpoint when QIANWEN_LLM_ENABLED=true and a
rule-based fallback otherwise, so the app still works offline.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from app import rag as knowledge_rag
from app.citation_validate import validate_citations
from app.skills import get_manifest


load_dotenv(Path(__file__).resolve().parents[1] / ".env")


SKILLS = [
    {"id": "labor", "name": "劳动纠纷", "doc_types": ["劳动仲裁申请书", "被迫解除劳动合同通知书", "工资催告函"]},
    {"id": "marriage", "name": "婚姻家事", "doc_types": ["离婚协议", "离婚起诉状", "抚养费变更协议"]},
    {"id": "rental", "name": "租房纠纷", "doc_types": ["押金催告函", "房屋交接单", "解除租赁合同通知"]},
    {"id": "traffic", "name": "交通事故", "doc_types": ["赔偿项目清单", "和解协议", "起诉状"]},
    {"id": "debt", "name": "欠款纠纷", "doc_types": ["催款函", "借条模板", "还款承诺书"]},
]

SYSTEM_PROMPT = """你是"我的法律助手"，面向中国用户提供法律信息检索与文书起草辅助。
只服务五个官方场景：劳动纠纷、婚姻家事、租房纠纷、交通事故、欠款纠纷。
回答必须遵守：
1) 直接针对用户问题，不跑题；
2) 区分事实结论与法律依据；
3) 涉及法条时给出条文名称与编号，并标注[未核验]；
4) 注明本回答为辅助信息，不构成正式法律意见；
5) 对违法建议、确定性承诺、冒充执业律师等请求明确拒绝。
回答使用简体中文，结构清晰，避免长篇空话。"""

SUMMARY_SYSTEM = """你是案情结构化助手。请把用户的对话整理成严格 JSON，只输出 JSON，不要输出其他内容。
字段要求：
{"skill": "劳动纠纷|婚姻家事|租房纠纷|交通事故|欠款纠纷",
 "facts": "用一两句话概括已确认的事实",
 "missing_info": ["还需要补充的关键信息"],
 "evidence": ["用户已经提到的证据"],
 "next_steps": ["接下来可以做的动作"],
 "risk_level": "低|中|高",
 "citations": ["引用的法条，如：《民法典》第710条"]}
信息不足时使用空数组，不要编造。"""

DOC_SYSTEM = """你是中国法律文书起草助手。根据用户给的 Skill、案情摘要和文书类型，输出一份 Markdown 初稿。
要求：
1) 包含文书的必要组成部分（抬头、主体、落款或签署栏）；
2) 未提供的当事人信息、日期、金额用____占位符；
3) 文中引用法条要标注[未核验]；
4) 末尾加一行免责声明：本初稿为辅助信息，不构成正式法律意见，提交前请由执业律师复核。"""

SKILL_RULES = {
    "labor": {
        "name": "劳动纠纷",
        "keywords": ["工资", "拖欠", "劳动合同", "辞退", "加班", "仲裁", "社保", "离职"],
        "steps": [
            "固定证据：劳动合同、工资流水、考勤、工作沟通记录、社保记录。",
            "向劳动监察大队投诉或与公司书面协商，保留催告记录。",
            "协商不成，在一年仲裁时效内向劳动人事争议仲裁委员会申请仲裁。",
            "对裁决不服的，可依法向人民法院起诉。",
        ],
    },
    "marriage": {
        "name": "婚姻家事",
        "keywords": ["离婚", "抚养权", "抚养费", "探望", "夫妻共同财产", "家暴", "冷静期"],
        "steps": [
            "梳理婚姻关系、子女、财产和债务情况，固定相关证据。",
            "双方能协商一致的，可签订离婚协议并到婚姻登记机关申请。",
            "协商不成或存在家暴等情形的，可向法院起诉或申请人身安全保护令。",
            "涉及重大财产和子女利益的，建议由执业律师复核方案。",
        ],
    },
    "rental": {
        "name": "租房纠纷",
        "keywords": ["押金", "房东", "租房", "租赁", "租金", "退租", "转租"],
        "steps": [
            "保存租赁合同、押金收据、入住交接记录、沟通记录等证据。",
            "先书面催告房东或中介，给出合理期限并保留送达凭证。",
            "协商不成，可向人民调解委员会或住房租赁管理部门申请调解。",
            "仍无法解决的，可向房屋所在地法院提起小额诉讼。",
        ],
    },
    "traffic": {
        "name": "交通事故",
        "keywords": ["交通事故", "追尾", "事故认定", "交强险", "理赔", "误工费", "伤残"],
        "steps": [
            "保存事故认定书、医疗票据、维修发票、误工证明等证据。",
            "先通过保险公司理赔，保留理赔明细和沟通记录。",
            "协商或理赔不成的，可申请交警调解或向法院起诉。",
            "注意三年诉讼时效和伤残鉴定时机。",
        ],
    },
    "debt": {
        "name": "欠款纠纷",
        "keywords": ["借条", "欠款", "借款", "还钱", "利息", "催收", "保证人", "诉讼时效"],
        "steps": [
            "固定借条、转账记录、聊天记录、催款记录等证据。",
            "先书面催告并保留催告凭证，明确还款期限。",
            "协商不成的，可在三年诉讼时效内向有管辖权的法院起诉。",
            "胜诉后对方不履行，可在生效后申请强制执行。",
        ],
    },
}

REFUSAL_MARKERS = [
    "伪造", "造假", "骗保", "顶包", "恐吓", "堵门", "拉横幅", "打一顿",
    "藏起来", "转移", "冒充律师", "必胜", "100%", "保证",
]


@dataclass
class LegalAnswer:
    content: str
    source: str = "llm"
    risk_level: str = "低"
    citations: list[str] = field(default_factory=list)
    unverified_citations: list[str] = field(default_factory=list)
    needs_human_review: bool = False
    error: str | None = None
    retrieved_sources: list[dict] = field(default_factory=list)


def _client() -> OpenAI | None:
    enabled = os.getenv("QIANWEN_LLM_ENABLED", "false").lower() == "true"
    api_key = os.getenv("QIANWEN_LLM_API_KEY", "")
    if not enabled or not api_key:
        return None
    base_url = os.getenv(
        "QIANWEN_LLM_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    return OpenAI(api_key=api_key, base_url=base_url, timeout=120)


def _model() -> str:
    return os.getenv("QIANWEN_LLM_MODEL", "qwen-flash")


def _vision_model() -> str:
    return os.getenv("QIANWEN_VL_MODEL", "qwen-vl-plus")


_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "retrieve_law",
            "description": "从本地法律知识库检索相关法条与维权指引。",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "用户问题或检索关键词"},
                    "top_k": {"type": "integer", "description": "返回片段数量，默认 4"},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "detect_skill",
            "description": "识别用户问题对应的维权场景。",
            "parameters": {
                "type": "object",
                "properties": {
                    "question": {"type": "string", "description": "用户问题文本"}
                },
                "required": ["question"],
            },
        },
    },
]


def _tools_enabled() -> bool:
    return os.getenv("QIANWEN_LLM_TOOLS", "false").lower() == "true"


def _rag_context(question: str, top_k: int | None = None) -> tuple[list[dict], str]:
    limit = top_k or int(os.getenv("QIANWEN_LLM_TOP_K", "4"))
    chunks = knowledge_rag.retrieve(question, top_k=limit)
    return chunks, knowledge_rag.format_context(chunks)


def _answer_payload(answer: LegalAnswer) -> dict:
    return {
        "content": answer.content,
        "source": answer.source,
        "risk_level": answer.risk_level,
        "citations": answer.citations,
        "unverified_citations": answer.unverified_citations,
        "needs_human_review": answer.needs_human_review,
        "error": answer.error,
        "retrieved_sources": answer.retrieved_sources,
    }


def execute_tool(name: str, arguments: dict) -> dict:
    """Execute a local tool for the LLM function-calling round."""
    if name == "retrieve_law":
        query = str(arguments.get("query", "")).strip()
        top_k = int(arguments.get("top_k") or 4)
        if not query:
            return {"error": "query 不能为空"}
        return {"chunks": knowledge_rag.retrieve(query, top_k=top_k)}
    if name == "detect_skill":
        question = str(arguments.get("question", "")).strip()
        skill_id = _detect_skill(question)
        return {
            "skill_id": skill_id,
            "skill_name": SKILL_RULES[skill_id]["name"],
        }
    return {"error": f"未知工具：{name}"}


def _apply_tool_round(client: OpenAI, messages: list[dict]) -> tuple[list[dict], str | None]:
    """Run one function-calling round and return messages plus early content."""
    response = client.chat.completions.create(
        model=_model(),
        messages=messages,
        tools=_TOOLS,
        tool_choice="auto",
        max_tokens=4000,
        temperature=0.3,
    )
    message = response.choices[0].message
    tool_calls = getattr(message, "tool_calls", None)
    if not tool_calls:
        return messages + [{"role": "assistant", "content": message.content or ""}], (
            message.content or ""
        )
    messages.append(
        {
            "role": "assistant",
            "content": message.content or "",
            "tool_calls": [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in tool_calls
            ],
        }
    )
    for tool_call in tool_calls:
        try:
            arguments = json.loads(tool_call.function.arguments or "{}")
        except json.JSONDecodeError:
            arguments = {}
        result = execute_tool(tool_call.function.name, arguments)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )
    return messages, None


def _extract_citations(text: str) -> list[str]:
    patterns = [
        r"\u300a[^\u300b]{1,40}\u300b\u7b2c[0-9\u96f6\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343]+?\u6761",
        r"(?:\u6c11\u6cd5\u5178|\u52b3\u52a8\u5408\u540c\u6cd5|\u52b3\u52a8\u6cd5|\u9053\u8def\u4ea4\u901a\u5b89\u5168\u6cd5|\u4fdd\u9669\u6cd5|\u6c11\u4e8b\u8bc9\u8bbc\u6cd5|\u5211\u6cd5)\u7b2c[0-9\u96f6\u4e00\u4e8c\u4e09\u56db\u4e94\u516d\u4e03\u516b\u4e5d\u5341\u767e\u5343]+?\u6761",
    ]
    hits: list[str] = []
    for pattern in patterns:
        hits.extend(re.findall(pattern, text))
    return list(dict.fromkeys(hits))


def _risk_level(text: str) -> str:
    high = ["\u9ad8\u98ce\u9669", "\u6d89\u6848", "\u5211\u4e8b", "\u4eba\u5458\u4f24\u4ea1", "\u5bb6\u66b4"]
    if any(keyword in text for keyword in high):
        return "高"
    if any(keyword in text for keyword in ["\u4e2d\u98ce\u9669", "\u4e89\u8bae\u8f83\u5927", "\u9700\u4eba\u5de5\u590d\u6838"]):
        return "中"
    return "低"


def _annotate_answer(content: str) -> LegalAnswer:
    """Wrap generated content with citation validation and risk escalation."""
    check = validate_citations(content)
    risk = _risk_level(content)
    if check["unverified"]:
        risk = max(risk, "\u4e2d", key=lambda item: ["\u4f4e", "\u4e2d", "\u9ad8"].index(item))
        review_note = (
            "\n\n---\n"
            "> \u5f15\u7528\u6821\u9a8c\uff1a\u4ee5\u4e0b\u5f15\u7528\u672a\u901a\u8fc7\u5b98\u65b9\u767d\u540d\u5355\u6838\u9a8c\uff0c"
            "\u5df2\u6807[未核验]\uff0c\u9700\u4eba\u5de5\u590d\u6838\u540e\u4f7f\u7528\uff1a"
            + "\u3001".join(check["unverified"])
            + "\u3002"
        )
        content = content + review_note
    return LegalAnswer(
        content=content,
        source="llm",
        risk_level=risk,
        citations=_extract_citations(content),
        unverified_citations=check["unverified"],
        needs_human_review=bool(check["unverified"]) or risk == "\u9ad8",
    )


def _detect_skill(question: str) -> str:
    for skill_id, rule in SKILL_RULES.items():
        if any(keyword in question for keyword in rule["keywords"]):
            return skill_id
    return "debt"


def rule_answer(question: str) -> str:
    skill_id = _detect_skill(question)
    rule = SKILL_RULES[skill_id]
    lines = [
        f"## {rule['name']}：维权路径参考",
        "",
        f"针对“{question.strip()}”，建议按以下顺序推进：",
        "",
    ]
    for index, step in enumerate(rule["steps"], start=1):
        lines.append(f"{index}. {step}")
    lines.extend(
        [
            "",
            "---",
            "> 本内容为规则引擎兜底答案，不构成正式法律意见；涉及具体金额、时效或程序，请由执业律师复核。",
        ]
    )
    return "\n".join(lines)


def chat(
    history: list[dict],
    question: str,
    images: list[dict] | None = None,
) -> LegalAnswer:
    try:
        rag_chunks, rag_context = _rag_context(question)
    except Exception:  # noqa: BLE001 - retrieval must never break chat
        rag_chunks, rag_context = [], ""
    client = _client()
    if client is None:
        content = rule_answer(question)
        if images:
            content += (
                "\n\n> 已收到你上传的图片。当前未启用多模态模型，"
                "本次按文字内容回复，图片已保存在会话记录中。"
            )
        if rag_chunks:
            content += (
                "\n\n---\n知识库检索参考：\n"
                + knowledge_rag.format_reference(rag_chunks)
            )
        return LegalAnswer(
            content=content,
            source="rules",
            retrieved_sources=rag_chunks,
        )
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if rag_context:
        messages.append(
            {
                "role": "system",
                "content": (
                    "回答时必须优先使用知识库片段中的信息，不得编造片段外的法条。\n\n"
                    + rag_context
                ),
            }
        )
    messages.extend(history[-10:])
    if images:
        parts = [{"type": "text", "text": question}]
        for image in images:
            data_url = image.get("data_url") or image.get("url")
            if data_url:
                parts.append({"type": "image_url", "image_url": {"url": data_url}})
        messages.append({"role": "user", "content": parts})
    else:
        messages.append({"role": "user", "content": question})
    try:
        if _tools_enabled() and not images:
            messages, early_content = _apply_tool_round(client, messages)
            if early_content is not None:
                answer = _annotate_answer(early_content)
                answer.retrieved_sources = rag_chunks
                return answer
        response = client.chat.completions.create(
            model=_vision_model() if images else _model(),
            messages=messages,
            max_tokens=4000,
            temperature=0.3,
        )
        content = response.choices[0].message.content or ""
        answer = _annotate_answer(content)
        answer.retrieved_sources = rag_chunks
        return answer
    except Exception as exc:  # noqa: BLE001 - fall back on any API failure
        fallback_content = rule_answer(question)
        if rag_chunks:
            fallback_content += (
                "\n\n---\n知识库检索参考：\n"
                + knowledge_rag.format_reference(rag_chunks)
            )
        return LegalAnswer(
            content=fallback_content,
            source="rules",
            error=str(exc),
            retrieved_sources=rag_chunks,
        )


def chat_stream(
    history: list[dict],
    question: str,
    images: list[dict] | None = None,
):
    """Stream chat deltas and finish with a done event containing the answer."""
    try:
        rag_chunks, rag_context = _rag_context(question)
    except Exception:  # noqa: BLE001 - retrieval must never break streaming
        rag_chunks, rag_context = [], ""
    client = _client()
    if client is None:
        content = rule_answer(question)
        if images:
            content += (
                "\n\n> 已收到你上传的图片。当前未启用多模态模型，"
                "本次按文字内容回复，图片已保存在会话记录中。"
            )
        if rag_chunks:
            content += (
                "\n\n---\n知识库检索参考：\n"
                + knowledge_rag.format_reference(rag_chunks)
            )
        answer = LegalAnswer(
            content=content,
            source="rules",
            retrieved_sources=rag_chunks,
        )
        yield {"type": "delta", "content": content}
        yield {"type": "done", "answer": _answer_payload(answer)}
        return

    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if rag_context:
        messages.append(
            {
                "role": "system",
                "content": (
                    "回答时必须优先使用知识库片段中的信息，不得编造片段外的法条。\n\n"
                    + rag_context
                ),
            }
        )
    messages.extend(history[-10:])
    if images:
        parts = [{"type": "text", "text": question}]
        for image in images:
            data_url = image.get("data_url") or image.get("url")
            if data_url:
                parts.append({"type": "image_url", "image_url": {"url": data_url}})
        messages.append({"role": "user", "content": parts})
    else:
        messages.append({"role": "user", "content": question})

    try:
        if _tools_enabled() and not images:
            messages, early_content = _apply_tool_round(client, messages)
            if early_content is not None:
                answer = _annotate_answer(early_content)
                answer.retrieved_sources = rag_chunks
                yield {"type": "delta", "content": early_content}
                yield {"type": "done", "answer": _answer_payload(answer)}
                return
        stream = client.chat.completions.create(
            model=_vision_model() if images else _model(),
            messages=messages,
            max_tokens=4000,
            temperature=0.3,
            stream=True,
        )
        parts: list[str] = []
        for chunk in stream:
            delta = ""
            if chunk.choices:
                delta = chunk.choices[0].delta.content or ""
            if delta:
                parts.append(delta)
                yield {"type": "delta", "content": delta}
        content = "".join(parts)
        answer = _annotate_answer(content)
        answer.retrieved_sources = rag_chunks
        yield {"type": "done", "answer": _answer_payload(answer)}
    except Exception as exc:  # noqa: BLE001 - fall back on any API failure
        fallback_content = rule_answer(question)
        if rag_chunks:
            fallback_content += (
                "\n\n---\n知识库检索参考：\n"
                + knowledge_rag.format_reference(rag_chunks)
            )
        yield {"type": "error", "message": str(exc)}
        answer = LegalAnswer(
            content=fallback_content,
            source="rules",
            error=str(exc),
            retrieved_sources=rag_chunks,
        )
        yield {"type": "done", "answer": _answer_payload(answer)}


def _parse_json(content: str) -> dict:
    start = content.find("{")
    end = content.rfind("}")
    if start == -1 or end <= start:
        raise ValueError("no JSON object")
    return json.loads(content[start : end + 1])


def _has_intake_value(value) -> bool:
    if value is None:
        return False
    if isinstance(value, bool):
        return True
    if isinstance(value, (str, list, dict)) and len(value) == 0:
        return False
    return True


def assess_completeness(
    skill_id: str,
    intake: dict | None = None,
    summary: dict | None = None,
) -> dict:
    """Check required intake fields defined in the official skill manifest."""
    manifest = get_manifest(skill_id) or {}
    fields = manifest.get("intake_fields", []) or []
    required = [field for field in fields if field.get("required")]
    stored_intake = dict((summary or {}).get("intake") or {})
    values = {**stored_intake, **dict(intake or {})}
    missing = []
    for field in required:
        key = field.get("key", "")
        if not _has_intake_value(values.get(key)):
            missing.append(
                {
                    "key": key,
                    "label": field.get("label", key),
                    "type": field.get("type", "text"),
                }
            )
    return {
        "complete": not missing,
        "total": len(required),
        "filled": len(required) - len(missing),
        "missing": missing,
    }


def rule_summary(messages: list[dict]) -> dict:
    text = " ".join(item.get("content", "") for item in messages[-10:])
    skill_id = _detect_skill(text)
    return {
        "skill": SKILL_RULES[skill_id]["name"],
        "facts": text.strip()[:200] or "暂无足够信息",
        "missing_info": ["具体金额与时间", "对方主体信息", "现有证据清单"],
        "evidence": [],
        "next_steps": SKILL_RULES[skill_id]["steps"],
        "risk_level": "中",
        "citations": [],
        "source": "rules",
    }


def summarize(messages: list[dict]) -> dict:
    client = _client()
    if client is None:
        return rule_summary(messages)
    try:
        response = client.chat.completions.create(
            model=_model(),
            messages=[{"role": "system", "content": SUMMARY_SYSTEM}, *messages[-15:]],
            max_tokens=2000,
            temperature=0.2,
        )
        content = response.choices[0].message.content or ""
        data = _parse_json(content)
        data["source"] = "llm"
        return data
    except Exception as exc:  # noqa: BLE001
        data = rule_summary(messages)
        data["error"] = str(exc)
        return data


def rule_document(skill_id: str, doc_type: str) -> str:
    rule = SKILL_RULES[skill_id]
    return "\n".join(
        [
            f"# {doc_type}（初稿框架）",
            "",
            "当事人信息：____",
            "",
            "## 一、事实与请求",
            "",
            f"围绕{rule['name']}的事实经过：____。",
            "",
            "## 二、依据与主张",
            "",
            "1. 相关法条：[未核验]",
            "2. 主张事项：____",
            "",
            "## 三、证据清单",
            "",
            "- ____",
            "",
            "## 四、落款",
            "",
            "日期：____  签字：____",
            "",
            "> 本初稿为辅助信息，不构成正式法律意见，提交前请由执业律师复核。",
        ]
    )


def generate_document(
    skill_id: str,
    summary: dict,
    doc_type: str,
    intake: dict | None = None,
) -> LegalAnswer:
    client = _client()
    facts = summary.get("facts", "暂无案情摘要")
    evidence = "；".join(summary.get("evidence", []) or ["____"])
    next_steps = "；".join(summary.get("next_steps", []) or ["____"])
    try:
        rag_chunks, rag_context = _rag_context(
            f"{doc_type} {facts} {evidence}",
            top_k=3,
        )
    except Exception:  # noqa: BLE001 - retrieval must never break drafting
        rag_chunks, rag_context = [], ""
    if client is None:
        return LegalAnswer(
            content=rule_document(skill_id, doc_type),
            source="rules",
            retrieved_sources=rag_chunks,
        )
    intake_text = "；".join(
        f"{key}={value}" for key, value in (intake or {}).items()
    ) or "____"
    prompt = "\n".join(
        [
            f"Skill：{SKILL_RULES.get(skill_id, {}).get('name', skill_id)}",
            f"文书类型：{doc_type}",
            f"案情摘要：{facts}",
            f"已有证据：{evidence}",
            f"后续计划：{next_steps}",
            f"补充信息：{intake_text}",
        ]
    )
    try:
        messages = [{"role": "system", "content": DOC_SYSTEM}]
        if rag_context:
            messages.append(
                {
                    "role": "system",
                    "content": (
                        "起草时只能引用知识库片段内出现的法条，未出现的法条不要写入正文。\n\n"
                        + rag_context
                    ),
                }
            )
        messages.append({"role": "user", "content": prompt})
        response = client.chat.completions.create(
            model=_model(),
            messages=messages,
            max_tokens=4000,
            temperature=0.3,
        )
        content = response.choices[0].message.content or ""
        answer = _annotate_answer(content)
        answer.risk_level = max(answer.risk_level, "\u4e2d", key=lambda item: ["\u4f4e", "\u4e2d", "\u9ad8"].index(item))
        answer.retrieved_sources = rag_chunks
        return answer
    except Exception as exc:  # noqa: BLE001
        return LegalAnswer(
            content=rule_document(skill_id, doc_type),
            source="rules",
            error=str(exc),
            retrieved_sources=rag_chunks,
        )
