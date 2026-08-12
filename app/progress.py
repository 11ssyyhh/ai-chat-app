from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from app import storage
from app.security import Principal, require_user


router = APIRouter(prefix="/api/cases", tags=["progress"])

STAGES = ("描述中", "分析中", "证据收集", "文书生成", "已归档")

PROCESS_TEMPLATES = {
    "labor": [
        {
            "node_key": "intake",
            "title": "情况梳理",
            "description": "整理入职、离职、工资标准与争议主张。",
            "materials": ["入职时间", "工资标准", "离职时间", "争议主张"],
            "deadline_days": 1,
            "stage": "描述中",
        },
        {
            "node_key": "evidence",
            "title": "证据固定",
            "description": "保存劳动关系与欠薪证据原件或清晰扫描件。",
            "materials": ["劳动合同", "工资流水", "考勤记录", "工作沟通记录", "社保记录"],
            "deadline_days": 3,
            "stage": "证据收集",
        },
        {
            "node_key": "written",
            "title": "书面沟通",
            "description": "向用人单位发出书面主张并保留送达记录。",
            "materials": ["催告函", "签收记录"],
            "deadline_days": 7,
            "stage": "分析中",
        },
        {
            "node_key": "arbitration",
            "title": "申请仲裁",
            "description": "在一年仲裁时效内向劳动人事争议仲裁委员会提交申请。",
            "materials": ["仲裁申请书", "证据清单", "身份材料"],
            "deadline_days": 30,
            "stage": "文书生成",
        },
        {
            "node_key": "review",
            "title": "人工复核",
            "description": "提交执业律师复核文书、证据与时效。",
            "materials": [],
            "deadline_days": 30,
            "stage": "文书生成",
        },
    ],
    "marriage": [
        {
            "node_key": "intake",
            "title": "情况梳理",
            "description": "整理婚姻、子女、财产与债务情况。",
            "materials": ["结婚时间", "子女情况", "共同财产", "共同债务"],
            "deadline_days": 1,
            "stage": "描述中",
        },
        {
            "node_key": "evidence",
            "title": "证据固定",
            "description": "保存身份、财产与抚养相关证据。",
            "materials": ["结婚证", "房产证", "银行流水", "抚养记录", "沟通记录"],
            "deadline_days": 3,
            "stage": "证据收集",
        },
        {
            "node_key": "written",
            "title": "协商或调解",
            "description": "与对方协商或在婚姻登记机关申请离婚登记。",
            "materials": ["离婚协议", "登记预约记录"],
            "deadline_days": 7,
            "stage": "分析中",
        },
        {
            "node_key": "lawsuit",
            "title": "诉讼或保护令",
            "description": "协商不成时依法起诉或申请人身安全保护令。",
            "materials": ["起诉状", "证据清单", "身份材料"],
            "deadline_days": 30,
            "stage": "文书生成",
        },
        {
            "node_key": "review",
            "title": "人工复核",
            "description": "由执业律师复核财产分割与抚养方案。",
            "materials": [],
            "deadline_days": 30,
            "stage": "文书生成",
        },
    ],
    "rental": [
        {
            "node_key": "intake",
            "title": "情况梳理",
            "description": "整理租赁合同、押金、费用与入住交接情况。",
            "materials": ["租赁合同", "押金收据", "入住交接记录"],
            "deadline_days": 1,
            "stage": "描述中",
        },
        {
            "node_key": "evidence",
            "title": "证据固定",
            "description": "保存合同、付款、维修与沟通证据。",
            "materials": ["租赁合同", "付款凭证", "沟通记录", "房屋现状照片"],
            "deadline_days": 3,
            "stage": "证据收集",
        },
        {
            "node_key": "written",
            "title": "书面催告",
            "description": "向房东或中介书面催告并保留送达凭证。",
            "materials": ["催告函", "送达记录"],
            "deadline_days": 7,
            "stage": "分析中",
        },
        {
            "node_key": "lawsuit",
            "title": "调解或诉讼",
            "description": "向人民调解委员会或房屋所在地法院主张权利。",
            "materials": ["起诉状", "证据清单", "身份材料"],
            "deadline_days": 30,
            "stage": "文书生成",
        },
        {
            "node_key": "review",
            "title": "人工复核",
            "description": "由执业律师复核合同条款与诉讼请求。",
            "materials": [],
            "deadline_days": 30,
            "stage": "文书生成",
        },
    ],
    "traffic": [
        {
            "node_key": "intake",
            "title": "情况梳理",
            "description": "整理事故经过、责任认定与损失项目。",
            "materials": ["事故时间", "责任认定", "损失项目"],
            "deadline_days": 1,
            "stage": "描述中",
        },
        {
            "node_key": "evidence",
            "title": "证据固定",
            "description": "保存事故、医疗、维修与误工证据。",
            "materials": ["事故认定书", "医疗票据", "维修发票", "误工证明"],
            "deadline_days": 3,
            "stage": "证据收集",
        },
        {
            "node_key": "insurance",
            "title": "保险理赔",
            "description": "向保险公司提交理赔并保留沟通记录。",
            "materials": ["理赔申请", "理赔明细", "沟通记录"],
            "deadline_days": 7,
            "stage": "分析中",
        },
        {
            "node_key": "lawsuit",
            "title": "调解或诉讼",
            "description": "协商不成时申请交警调解或向法院起诉。",
            "materials": ["起诉状", "证据清单", "伤残鉴定材料"],
            "deadline_days": 30,
            "stage": "文书生成",
        },
        {
            "node_key": "review",
            "title": "人工复核",
            "description": "由执业律师复核赔偿项目与诉讼时效。",
            "materials": [],
            "deadline_days": 30,
            "stage": "文书生成",
        },
    ],
    "debt": [
        {
            "node_key": "intake",
            "title": "情况梳理",
            "description": "整理借款金额、约定利息与还款期限。",
            "materials": ["借款金额", "借款凭证", "还款期限", "利息约定"],
            "deadline_days": 1,
            "stage": "描述中",
        },
        {
            "node_key": "evidence",
            "title": "证据固定",
            "description": "保存借条、转账记录与催收记录。",
            "materials": ["借条", "转账记录", "聊天记录", "催收记录"],
            "deadline_days": 3,
            "stage": "证据收集",
        },
        {
            "node_key": "written",
            "title": "书面催告",
            "description": "向对方发出书面催告并保留送达凭证。",
            "materials": ["催款函", "送达记录"],
            "deadline_days": 7,
            "stage": "分析中",
        },
        {
            "node_key": "lawsuit",
            "title": "诉讼或支付令",
            "description": "在三年诉讼时效内向有管辖权法院主张权利。",
            "materials": ["起诉状", "证据清单", "身份材料"],
            "deadline_days": 30,
            "stage": "文书生成",
        },
        {
            "node_key": "review",
            "title": "人工复核",
            "description": "由执业律师复核利息上限、担保与时效。",
            "materials": [],
            "deadline_days": 30,
            "stage": "文书生成",
        },
    ],
}


def add_days(iso_value: str, days: int) -> str:
    parsed = datetime.fromisoformat(iso_value)
    return (parsed + timedelta(days=days)).isoformat(timespec="seconds")


def _template_for(skill_id: str) -> list[dict]:
    return PROCESS_TEMPLATES.get(skill_id, PROCESS_TEMPLATES["debt"])


def ensure_process_plan(case: dict) -> list[dict]:
    existing = storage.list_process_nodes(
        case["id"],
        case["tenant_id"],
        case["user_id"],
    )
    if existing:
        return existing
    base_time = storage.now_iso()
    for index, node in enumerate(_template_for(case.get("skill_id", ""))):
        storage.create_process_node(
            case["id"],
            case["tenant_id"],
            case["user_id"],
            {
                "skill_id": case.get("skill_id", ""),
                "node_key": node["node_key"],
                "title": node["title"],
                "description": node["description"],
                "materials": node["materials"],
                "deadline_days": node["deadline_days"],
                "deadline_at": add_days(base_time, node["deadline_days"]),
                "sort_order": index,
                "stage": node["stage"],
                "status": "pending",
            },
        )
    return storage.list_process_nodes(
        case["id"],
        case["tenant_id"],
        case["user_id"],
    )


def _parse_iso(value: str | None):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value)
    except ValueError:
        return None


def build_reminders(nodes: list[dict]) -> list[dict]:
    now = datetime.now(timezone.utc)
    reminders = []
    for node in nodes:
        if node.get("status") != "pending":
            continue
        deadline = _parse_iso(node.get("deadline_at"))
        if deadline is None:
            continue
        days_left = (deadline - now).days
        if days_left < 0:
            kind = "overdue"
        elif days_left <= 3:
            kind = "urgent"
        elif days_left <= 7:
            kind = "upcoming"
        else:
            continue
        reminders.append(
            {
                "node_id": node["id"],
                "node_key": node.get("node_key"),
                "title": node.get("title"),
                "deadline_at": node.get("deadline_at"),
                "kind": kind,
            }
        )
    return reminders


def _ensure_case(case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    if case is None:
        raise HTTPException(status_code=404, detail="案件不存在")
    return case


def _ensure_node(node_id: str, case_id: str, principal: Principal) -> dict:
    node = storage.get_process_node(
        node_id,
        case_id,
        principal.tenant_id,
        principal.id,
    )
    if node is None:
        raise HTTPException(status_code=404, detail="流程节点不存在")
    return node


def _sync_case_stage(case: dict, principal: Principal):
    nodes = storage.list_process_nodes(
        case["id"],
        principal.tenant_id,
        principal.id,
    )
    completed = [node for node in nodes if node.get("status") == "completed"]
    if not completed:
        return
    latest = max(completed, key=lambda node: node.get("sort_order", 0))
    target = latest.get("stage", "")
    current = case.get("stage", "")
    if target in STAGES and current in STAGES:
        if STAGES.index(target) > STAGES.index(current):
            storage.update_case(
                case["id"],
                {"stage": target},
                principal.tenant_id,
                principal.id,
                principal.id,
            )
            storage.add_case_audit(
                case["id"],
                "stage_advanced",
                principal.id,
                {"stage": target, "node": latest.get("node_key")},
            )


@router.get("/{case_id}/progress")
def get_progress(
    case_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    nodes = ensure_process_plan(case)
    completed = sum(1 for node in nodes if node.get("status") == "completed")
    total = len(nodes)
    progress = round(completed / total * 100) if total else 0
    return {
        "case_id": case_id,
        "skill_id": case.get("skill_id", ""),
        "stage": case.get("stage", ""),
        "progress": progress,
        "nodes": nodes,
        "reminders": build_reminders(nodes),
    }


@router.post("/{case_id}/progress/{node_id}/complete")
def complete_node(
    case_id: str,
    node_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    node = _ensure_node(node_id, case_id, principal)
    storage.update_process_node(
        node_id,
        case_id,
        {"status": "completed", "completed_at": storage.now_iso()},
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "process_node_completed",
        principal.id,
        {"node": node.get("node_key")},
    )
    _sync_case_stage(case, principal)
    return get_progress(case_id, principal)


@router.post("/{case_id}/progress/{node_id}/skip")
def skip_node(
    case_id: str,
    node_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    node = _ensure_node(node_id, case_id, principal)
    storage.update_process_node(
        node_id,
        case_id,
        {"status": "skipped", "completed_at": storage.now_iso()},
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "process_node_skipped",
        principal.id,
        {"node": node.get("node_key")},
    )
    return get_progress(case_id, principal)


@router.post("/{case_id}/progress/{node_id}/reopen")
def reopen_node(
    case_id: str,
    node_id: str,
    principal: Principal = Depends(require_user),
):
    case = _ensure_case(case_id, principal)
    node = _ensure_node(node_id, case_id, principal)
    storage.update_process_node(
        node_id,
        case_id,
        {"status": "pending", "completed_at": None},
        principal.tenant_id,
        principal.id,
    )
    storage.add_case_audit(
        case_id,
        "process_node_reopened",
        principal.id,
        {"node": node.get("node_key")},
    )
    return get_progress(case_id, principal)
