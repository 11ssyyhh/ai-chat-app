"""M5 module center: clients, research, billing, strategy, hearing and overview."""

import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import storage
from app.knowledge.china_laws import TOPICS
from app.security import Principal, require_user


router = APIRouter(prefix="/api", tags=["modules"])


class ClientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    contact: str = Field(default="", max_length=200)
    company: str = Field(default="", max_length=200)
    source: str = Field(default="", max_length=60)
    notes: str = Field(default="", max_length=2000)


class ClientUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    contact: str | None = Field(default=None, max_length=200)
    company: str | None = Field(default=None, max_length=200)
    source: str | None = Field(default=None, max_length=60)
    notes: str | None = Field(default=None, max_length=2000)


class ResearchNoteCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(default="", max_length=20000)
    case_id: str | None = None
    tags: list[str] = Field(default_factory=list)


class ResearchNoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = Field(default=None, max_length=20000)
    case_id: str | None = None
    tags: list[str] | None = None


class TimeEntryCreate(BaseModel):
    case_id: str | None = None
    entry_date: str = Field(min_length=1, max_length=40)
    hours: float = Field(ge=0, le=168)
    rate: float = Field(default=0, ge=0)
    fee_type: str = Field(default="hourly", max_length=30)
    note: str = Field(default="", max_length=2000)


class TimeEntryUpdate(BaseModel):
    case_id: str | None = None
    entry_date: str | None = Field(default=None, min_length=1, max_length=40)
    hours: float | None = Field(default=None, ge=0, le=168)
    rate: float | None = Field(default=None, ge=0)
    fee_type: str | None = Field(default=None, max_length=30)
    note: str | None = Field(default=None, max_length=2000)


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


@router.get("/modules/overview")
def module_overview(principal: Principal = Depends(require_user)):
    return storage.module_overview(principal.tenant_id, principal.id)


@router.get("/clients")
def list_clients(principal: Principal = Depends(require_user)):
    return {"clients": storage.list_clients(principal.tenant_id, principal.id)}


@router.post("/clients", status_code=201)
def create_client(payload: ClientCreate, principal: Principal = Depends(require_user)):
    return storage.create_client(principal.tenant_id, principal.id, payload.model_dump())


@router.put("/clients/{client_id}")
def update_client(
    client_id: str,
    payload: ClientUpdate,
    principal: Principal = Depends(require_user),
):
    client = storage.update_client(
        client_id,
        payload.model_dump(exclude_none=True),
        principal.tenant_id,
        principal.id,
    )
    if client is None:
        raise HTTPException(status_code=404, detail="客户不存在")
    return client


@router.delete("/clients/{client_id}", status_code=204)
def delete_client(client_id: str, principal: Principal = Depends(require_user)):
    if not storage.delete_client(client_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="客户不存在")
    return None


@router.get("/research/search")
def research_search(q: str = "", principal: Principal = Depends(require_user)):
    query = (q or "").strip().lower()
    if not query:
        return {"results": TOPICS}
    results = [
        topic
        for topic in TOPICS
        if query
        in " ".join(
            [
                str(topic.get("title", "")),
                str(topic.get("summary", "")),
                " ".join(topic.get("laws", [])),
                " ".join(topic.get("keywords", [])),
            ]
        ).lower()
    ]
    return {"results": results}


@router.get("/research/notes")
def list_research_notes(principal: Principal = Depends(require_user)):
    return {"notes": storage.list_research_notes(principal.tenant_id, principal.id)}


@router.post("/research/notes", status_code=201)
def create_research_note(
    payload: ResearchNoteCreate,
    principal: Principal = Depends(require_user),
):
    return storage.create_research_note(
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )


@router.put("/research/notes/{note_id}")
def update_research_note(
    note_id: str,
    payload: ResearchNoteUpdate,
    principal: Principal = Depends(require_user),
):
    note = storage.update_research_note(
        note_id,
        payload.model_dump(exclude_none=True),
        principal.tenant_id,
        principal.id,
    )
    if note is None:
        raise HTTPException(status_code=404, detail="研究备忘不存在")
    return note


@router.delete("/research/notes/{note_id}", status_code=204)
def delete_research_note(note_id: str, principal: Principal = Depends(require_user)):
    if not storage.delete_research_note(note_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="研究备忘不存在")
    return None


@router.get("/billing/timesheets")
def list_timesheets(principal: Principal = Depends(require_user)):
    return {"entries": storage.list_time_entries(principal.tenant_id, principal.id)}


@router.post("/billing/timesheets", status_code=201)
def create_timesheet(payload: TimeEntryCreate, principal: Principal = Depends(require_user)):
    if payload.case_id:
        _ensure_case(payload.case_id, principal)
    return storage.create_time_entry(
        principal.tenant_id,
        principal.id,
        payload.model_dump(),
    )


@router.put("/billing/timesheets/{entry_id}")
def update_timesheet(
    entry_id: str,
    payload: TimeEntryUpdate,
    principal: Principal = Depends(require_user),
):
    if payload.case_id:
        _ensure_case(payload.case_id, principal)
    entry = storage.update_time_entry(
        entry_id,
        payload.model_dump(exclude_none=True),
        principal.tenant_id,
        principal.id,
    )
    if entry is None:
        raise HTTPException(status_code=404, detail="工时记录不存在")
    return entry


@router.delete("/billing/timesheets/{entry_id}", status_code=204)
def delete_timesheet(entry_id: str, principal: Principal = Depends(require_user)):
    if not storage.delete_time_entry(entry_id, principal.tenant_id, principal.id):
        raise HTTPException(status_code=404, detail="工时记录不存在")
    return None


@router.get("/billing/report")
def billing_report(principal: Principal = Depends(require_user)):
    return storage.time_billing_summary(principal.tenant_id, principal.id)


def _amount_value(raw: str) -> float:
    match = re.search(r"\d+(?:\.\d+)?", raw or "")
    return float(match.group(0)) if match else 0


def _court_fee(amount: float) -> float:
    if amount <= 10000:
        return 50
    if amount <= 100000:
        return 50 + (amount - 10000) * 0.025
    if amount <= 200000:
        return 2300 + (amount - 100000) * 0.02
    return 4300 + (amount - 200000) * 0.015


def _risk_level(summary: dict) -> str:
    text = " ".join(str(value) for value in (summary or {}).values())
    if any(word in text for word in ("涉刑", "刑事", "家暴", "高风险", "人身安全")):
        return "高"
    if any(word in text for word in ("中风险", "争议较大", "需要人工复核")):
        return "中"
    return "低"


def _strategy_paths(skill_id: str) -> list[dict]:
    common_execution = {
        "name": "执行",
        "steps": ["取得生效文书", "查询对方财产线索", "申请强制执行"],
        "pros": "胜诉后通过法院强制措施实现权益",
        "cons": "周期较长，依赖对方财产情况",
    }
    if skill_id == "labor":
        return [
            {
                "name": "劳动仲裁",
                "steps": ["固定劳动关系证据", "向劳动人事争议仲裁委员会申请", "不服裁决可起诉"],
                "pros": "前置程序，周期相对短，举证责任倾斜",
                "cons": "裁决可能被起诉，需保留时效",
            },
            {
                "name": "调解",
                "steps": ["与单位协商", "仲裁委组织调解", "签订调解协议"],
                "pros": "成本低，可快速回款",
                "cons": "对方不同意时仍需仲裁",
            },
            common_execution,
        ]
    if skill_id == "marriage":
        return [
            {
                "name": "协商/调解",
                "steps": ["梳理财产与子女情况", "签署离婚协议或调解协议", "办理登记或司法确认"],
                "pros": "保护隐私，成本低",
                "cons": "一方不配合时无法推进",
            },
            {
                "name": "诉讼",
                "steps": ["准备起诉状与证据", "法院立案", "开庭审理"],
                "pros": "对财产、抚养争议有强制力",
                "cons": "周期长，涉及隐私",
            },
            common_execution,
        ]
    if skill_id == "rental":
        return [
            {
                "name": "协商/调解",
                "steps": ["书面催告", "社区或调解委员会介入", "签订调解协议"],
                "pros": "快速，成本低",
                "cons": "无强制执行力",
            },
            {
                "name": "诉讼",
                "steps": ["整理合同与付款证据", "向房屋所在地法院起诉", "申请强制执行"],
                "pros": "裁判结果可执行",
                "cons": "周期较长",
            },
            common_execution,
        ]
    if skill_id == "traffic":
        return [
            {
                "name": "保险理赔",
                "steps": ["提交事故认定书", "整理医疗/维修票据", "与保险公司协商"],
                "pros": "无需诉讼即可获赔",
                "cons": "对方拖延或额度争议时停滞",
            },
            {
                "name": "诉讼",
                "steps": ["整理损失清单", "向法院起诉", "申请鉴定"],
                "pros": "责任与金额由法院认定",
                "cons": "周期长，需垫付诉讼费",
            },
            common_execution,
        ]
    return [
        {
            "name": "协商/调解",
            "steps": ["书面催告", "达成还款/调解协议", "保留履约记录"],
            "pros": "成本低，保留关系",
            "cons": "对方不履行时仍需诉讼",
        },
        {
            "name": "诉讼",
            "steps": ["整理借据与转账记录", "向有管辖权的法院起诉", "申请财产保全"],
            "pros": "判决可强制执行",
            "cons": "周期较长",
        },
        common_execution,
    ]


def _opponent_anticipation(skill_id: str) -> list[str]:
    return {
        "labor": ["否认劳动关系", "主张工资已足额支付", "仲裁时效抗辩"],
        "marriage": ["否认共同财产范围", "争夺抚养权", "主张债务为共同债务"],
        "rental": ["主张押金抵扣维修", "主张房屋损坏赔偿", "主张转租违约"],
        "traffic": ["责任比例争议", "医疗关联性异议", "误工费标准异议"],
        "debt": ["主张已还款", "诉讼时效届满", "利息约定不明"],
    }.get(skill_id, ["否认关键事实", "时效抗辩", "证据真实性异议"])


@router.post("/cases/{case_id}/strategy")
def case_strategy(case_id: str, principal: Principal = Depends(require_user)):
    case = _ensure_case(case_id, principal)
    skill_id = case.get("skill_id", "")
    summary = dict(case.get("summary") or {})
    amount = _amount_value(str(case.get("amount") or summary.get("amount") or ""))
    court_fee = round(_court_fee(amount), 2)
    lawyer_fee = round(max(3000, amount * 0.08), 2)
    execution_cost = round(amount * 0.01, 2)
    interest_estimate = round(amount * 0.05, 2)
    dates = re.findall(r"\d{4}[-年/.]\d{1,2}(?:[-月/.]\d{1,2})?", str(summary))
    amounts = re.findall(r"\d+(?:\.\d+)?", str(case.get("amount") or ""))
    return {
        "case_id": case_id,
        "facts": {
            "summary": summary.get("facts", ""),
            "dates": list(dict.fromkeys(dates)),
            "amounts": amounts,
        },
        "risk_level": _risk_level(summary),
        "claims": {
            "请求权基础": "需结合案由与法律规定确定，如合同之债、侵权之债或法定责任",
            "举证责任": "主张方对事实承担举证责任，特殊侵权/劳动案件存在举证责任倒置或倾斜",
            "抗辩点": _opponent_anticipation(skill_id),
        },
        "compensation_estimate": {
            "标的额": amount,
            "诉讼费估算": court_fee,
            "律师费估算": lawyer_fee,
            "执行成本估算": execution_cost,
            "年化利息估算": interest_estimate,
            "说明": "以上为规则引擎粗算，具体以法院/律师收费规定为准",
        },
        "paths": _strategy_paths(skill_id),
        "opponent_preview": _opponent_anticipation(skill_id),
        "source": "rules",
        "needs_human_review": True,
    }


@router.post("/cases/{case_id}/hearing/outline")
def hearing_outline(case_id: str, principal: Principal = Depends(require_user)):
    case = _ensure_case(case_id, principal)
    parties = storage.list_case_parties(case_id, principal.tenant_id, principal.id)
    evidence = storage.list_evidence_items(case_id, principal.tenant_id, principal.id)
    summary = dict(case.get("summary") or {})
    question_items = []
    for party in parties:
        role = party.get("role", "")
        name = party.get("name", "")
        if role in {"原告", "申请人"}:
            question_items.append(f"对{name}：围绕事实经过、金额计算、时间节点逐项发问")
        elif role in {"被告", "被申请人"}:
            question_items.append(f"对{name}：围绕抗辩理由、证据来源、付款记录发问")
        else:
            question_items.append(f"对{name}：围绕与案件相关的事实与权属关系发问")
    cross_items = []
    for item in evidence:
        cross_items.append(
            f"{item.get('name', '')}：真实性（原件核对）、合法性（取得方式）、关联性（证明目的）"
        )
    debate_points = summary.get("next_steps") or ["围绕事实与法律适用发表辩论意见", "回应对方抗辩点"]
    return {
        "case_id": case_id,
        "title": f"{case.get('title', '')} 庭审提纲",
        "question_outline": question_items or ["尚未登记当事人，请先完善当事人信息"],
        "cross_examination": cross_items or ["尚未登记证据，请先完善证据清单"],
        "debate_points": debate_points,
        "checklist": [
            "携带当事人身份证明与授权材料",
            "携带证据原件",
            "核对开庭时间与法庭地点",
            "确认举证期限与质证安排",
        ],
        "source": "rules",
        "needs_human_review": True,
    }
