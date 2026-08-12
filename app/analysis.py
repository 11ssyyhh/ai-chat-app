"""M6 case analysis and hearing assistance reports."""

import re

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import storage
from app.modules import (
    _amount_value,
    _court_fee,
    _opponent_anticipation,
    _risk_level,
    _strategy_paths,
)
from app.security import Principal, require_user


router = APIRouter(prefix="/api/cases", tags=["analysis"])

RESULT_PATTERN = "^(胜诉|败诉|调解|其他)$"


class HearingSummaryCreate(BaseModel):
    hearing_date: str | None = Field(default=None, max_length=40)
    summary: str = Field(default="", max_length=20000)
    focus_points: list[str] = Field(default_factory=list)
    supplementary_opinions: list[str] = Field(default_factory=list)
    judgment_prediction: str = Field(default="", max_length=5000)


class PostJudgmentCreate(BaseModel):
    judgment_date: str | None = Field(default=None, max_length=40)
    result: str = Field(default="胜诉", pattern=RESULT_PATTERN)
    appeal_notes: str = Field(default="", max_length=5000)
    execution_notes: str = Field(default="", max_length=5000)


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


def _save_report(
    case_id: str,
    principal: Principal,
    report_type: str,
    title: str,
    content: dict,
) -> dict:
    report = storage.create_case_analysis_report(
        case_id,
        principal.tenant_id,
        principal.id,
        report_type,
        title,
        content,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "analysis_report_created",
        principal.id,
        {"report_type": report_type, "report_id": report["id"]},
    )
    return report


def _win_probability(case: dict, evidence: list[dict]) -> dict:
    base = {
        "labor": 0.65,
        "marriage": 0.55,
        "rental": 0.6,
        "traffic": 0.65,
        "debt": 0.6,
    }.get(case.get("skill_id", ""), 0.55)
    factors = ["基础参考区间按案由类型估算"]
    required = [item for item in evidence if item.get("required")]
    uploaded = [item for item in required if item.get("file_name")]
    if required and len(uploaded) == len(required):
        base += 0.1
        factors.append("必填证据已全部上传")
    elif required:
        base -= 0.1
        factors.append(f"有 {len(required) - len(uploaded)} 项必填证据未上传")
    elif not evidence:
        base -= 0.05
        factors.append("尚未登记证据，建议先完善证据清单")
    risk = _risk_level(dict(case.get("summary") or {}))
    if risk == "高":
        base -= 0.1
        factors.append("风险等级为高，预判区间下调")
    elif risk == "低":
        base += 0.05
        factors.append("风险等级为低，预判区间上调")
    low = round(max(0.25, min(0.9, base - 0.1)) * 100)
    high = round(max(0.25, min(0.9, base + 0.1)) * 100)
    return {
        "range": f"{low}%-{high}%",
        "low": low,
        "high": high,
        "factors": factors,
        "说明": "参考类案与证据完整性给出的规则估算，不构成结果承诺",
    }


def _appeal_analysis(result: str) -> str:
    if result == "胜诉":
        return "对方可能上诉，需在15日内跟进对方是否上诉并准备二审应诉；一审证据与庭审记录应完整归档。"
    if result == "败诉":
        return "应在15日上诉期内评估改判空间；优先核对判决认定的关键事实、程序问题与适用法律错误。"
    if result == "调解":
        return "调解书生效后通常不可上诉，重点转为履行监督与执行保障。"
    return "根据裁判文书类型判断是否属于可上诉范围，并核对上诉期。"


def _execution_plan(result: str) -> list[str]:
    steps = [
        "取得生效裁判文书或调解书",
        "核对履行期限并计算逾期利息",
        "查询被执行财产线索并续封续冻",
        "必要时申请强制执行",
    ]
    if result == "败诉":
        steps.insert(0, "先完成上诉期评估，再决定是否进入执行准备")
    return steps


@router.post("/{case_id}/analysis/strategy")
def generate_strategy(case_id: str, principal: Principal = Depends(require_user)):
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
    evidence = storage.list_evidence_items(case_id, principal.tenant_id, principal.id)
    content = {
        "case_id": case_id,
        "facts": {
            "summary": summary.get("facts", ""),
            "dates": list(dict.fromkeys(dates)),
            "amounts": amounts,
        },
        "risk_level": _risk_level(summary),
        "win_probability": _win_probability(case, evidence),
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
    report = _save_report(
        case_id,
        principal,
        "strategy",
        f"{case.get('title', '')} 策略分析",
        content,
    )
    return {**content, "report_id": report["id"], "created_at": report["created_at"], "saved": True}


@router.post("/{case_id}/analysis/hearing-outline")
def generate_hearing_outline(case_id: str, principal: Principal = Depends(require_user)):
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
    debate_points = summary.get("next_steps") or [
        "围绕事实与法律适用发表辩论意见",
        "回应对方抗辩点",
    ]
    content = {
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
    report = _save_report(
        case_id,
        principal,
        "hearing_outline",
        f"{case.get('title', '')} 庭审提纲",
        content,
    )
    return {**content, "report_id": report["id"], "created_at": report["created_at"], "saved": True}


@router.post("/{case_id}/analysis/hearing-summary")
def save_hearing_summary(
    case_id: str,
    payload: HearingSummaryCreate,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    focus_points = payload.focus_points or ["围绕举证质证与争议焦点确认裁判倾向"]
    supplementary = payload.supplementary_opinions or ["庭后补充书面质证意见与辩论意见"]
    prediction = payload.judgment_prediction or "结合庭审陈述与证据完整性预判，需人工复核后定稿"
    content = {
        "hearing_date": payload.hearing_date or "",
        "summary": payload.summary,
        "focus_points": focus_points,
        "supplementary_opinions": supplementary,
        "judgment_prediction": prediction,
        "source": "rules",
        "needs_human_review": True,
    }
    report = _save_report(
        case_id,
        principal,
        "hearing_summary",
        f"{case.get('title', '')} 庭审小结",
        content,
    )
    return {**content, "report_id": report["id"], "created_at": report["created_at"], "saved": True}


@router.post("/{case_id}/analysis/post-judgment")
def save_post_judgment(
    case_id: str,
    payload: PostJudgmentCreate,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    appeal = {
        "可行性": _appeal_analysis(payload.result),
        "补充说明": payload.appeal_notes or "请结合判决书查明事实、法律适用与程序问题补充评估",
    }
    execution = _execution_plan(payload.result)
    if payload.execution_notes:
        execution.append({"备注": payload.execution_notes})
    content = {
        "judgment_date": payload.judgment_date or "",
        "result": payload.result,
        "appeal_analysis": appeal,
        "execution_plan": execution,
        "source": "rules",
        "needs_human_review": True,
    }
    report = _save_report(
        case_id,
        principal,
        "post_judgment",
        f"{case.get('title', '')} 判后分析",
        content,
    )
    return {**content, "report_id": report["id"], "created_at": report["created_at"], "saved": True}


@router.post("/{case_id}/analysis/opponent")
def simulate_opponent(case_id: str, principal: Principal = Depends(require_user)):
    case = _ensure_case(case_id, principal)
    evidence = storage.list_evidence_items(case_id, principal.tenant_id, principal.id)
    opponent_arguments = _opponent_anticipation(case.get("skill_id", ""))
    missing = [
        {"evidence": item.get("name", ""), "issue": "必填证据未上传"}
        for item in evidence
        if item.get("required") and not item.get("file_name")
    ]
    if not missing:
        missing = [{"evidence": "现有证据", "issue": "需核对原件与证明目的对应关系"}]
    rebuttal_points = [
        {"对方主张": argument, "回应建议": f"围绕{argument}准备书面反驳并固定证据"}
        for argument in opponent_arguments
    ]
    content = {
        "opponent_arguments": opponent_arguments,
        "evidence_weaknesses": missing,
        "rebuttal_points": rebuttal_points,
        "preparation_checklist": [
            "整理对对方证据的三性质证意见",
            "准备反驳对方抗辩的书面材料",
            "模拟法官追问并固定陈述口径",
        ],
        "source": "rules",
        "needs_human_review": True,
    }
    report = _save_report(
        case_id,
        principal,
        "opponent_simulation",
        f"{case.get('title', '')} 对手质证演练",
        content,
    )
    return {**content, "report_id": report["id"], "created_at": report["created_at"], "saved": True}


@router.get("/{case_id}/analysis")
def list_analysis_reports(case_id: str, principal: Principal = Depends(require_user)):
    _ensure_case(case_id, principal)
    reports = storage.list_case_analysis_reports(
        case_id,
        principal.tenant_id,
        principal.id,
    )
    return {"reports": reports}


@router.get("/{case_id}/analysis/{report_id}")
def get_analysis_report(
    case_id: str,
    report_id: str,
    principal: Principal = Depends(require_user),
):
    _ensure_case(case_id, principal)
    report = storage.get_case_analysis_report(
        report_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if report is None:
        raise HTTPException(status_code=404, detail="分析报告不存在")
    return report
