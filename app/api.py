import base64
import json

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi import File, Form, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel, Field

from app import legal_llm, storage
from app.agents import AGENT_CATALOG, OrchestratorAgent
from app.knowledge.china_laws import TOPICS
from app.security import Principal, require_principal, require_user
from app.uploads import (
    IMAGE_EXTENSIONS,
    MAX_IMAGE_BYTES,
    safe_segment,
    save_upload,
    upload_disk_path,
)


router = APIRouter(prefix="/api")
orchestrator = OrchestratorAgent()


class ChatCreate(BaseModel):
    title: str = "新会话"


class MessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    case_id: str | None = None


def _chat_owner(principal: Principal) -> dict:
    if principal.is_user:
        return {
            "tenant_id": principal.tenant_id,
            "user_id": principal.id,
            "guest_id": None,
        }
    return {
        "tenant_id": None,
        "user_id": None,
        "guest_id": principal.id,
    }


def _messages_for_summary(chat_id: str) -> list[dict]:
    return [
        {"role": message["role"], "content": message["content"]}
        for message in storage.list_messages(chat_id)
    ]


def _merge_case_summary(existing: dict, incoming: dict) -> dict:
    merged = dict(existing or {})
    for key, value in (incoming or {}).items():
        if key == "citations":
            existing_citations = list(merged.get("citations") or [])
            new_citations = list(value or [])
            merged["citations"] = list(dict.fromkeys(existing_citations + new_citations))
        else:
            merged[key] = value
    return merged


def _update_case_summary(chat_id: str, case_id: str, principal: Principal) -> dict:
    case = storage.get_case(case_id, principal.tenant_id, principal.id)
    current_summary = dict((case or {}).get("summary") or {})
    try:
        generated = legal_llm.summarize(_messages_for_summary(chat_id))
        if not isinstance(generated, dict) or generated.get("error"):
            raise ValueError("case summary generation failed")
        merged_summary = _merge_case_summary(current_summary, generated)
        storage.update_case(
            case_id,
            {"summary": merged_summary},
            principal.tenant_id,
            principal.id,
            principal.id,
        )
        storage.add_case_audit(
            case_id,
            "summary_updated",
            principal.id,
            {"fields": ["summary"]},
        )
        return merged_summary
    except Exception:
        storage.add_case_audit(
            case_id,
            "summary_update_failed",
            principal.id,
            {"fields": ["summary"]},
        )
        return current_summary


async def _image_meta_from_upload(
    principal: Principal,
    chat_id: str,
    file: UploadFile,
) -> dict:
    original_name = (file.filename or "image.png").split("\\")[-1].split("/")[-1]
    extension = original_name.rsplit(".", 1)[-1].lower() if "." in original_name else ""
    extension = f".{extension}"
    if extension not in IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持 jpg/png/webp/gif 图片")
    content = await file.read()
    if len(content) > MAX_IMAGE_BYTES:
        raise HTTPException(status_code=413, detail="图片不能超过 10MB")
    owner = principal.tenant_id or principal.id
    relative_dir = f"data/uploads/{safe_segment(owner)}/chat/{safe_segment(chat_id)}"
    relative_path = save_upload(relative_dir, original_name, content)
    return {
        "file_name": original_name,
        "path": relative_path,
        "mime": file.content_type or "image/png",
        "size": len(content),
    }


def _run_chat(
    chat_id: str,
    content: str,
    case_id: str | None,
    principal: Principal,
    images: list[dict] | None = None,
) -> dict:
    if not storage.get_chat(chat_id, **_chat_owner(principal)):
        raise HTTPException(status_code=404, detail="会话不存在")
    if case_id:
        if not principal.is_user:
            raise HTTPException(status_code=403, detail="访客模式无法关联案件")
        if not storage.get_case(case_id, principal.tenant_id, principal.id):
            raise HTTPException(status_code=404, detail="关联案件不存在")

    meta = {"images": images} if images else None
    user_message = storage.add_message(chat_id, "user", content, meta)
    existing_messages = storage.list_messages(chat_id)
    if len(existing_messages) == 1:
        storage.touch_chat(chat_id, title=content[:20])

    history = [
        {"role": message["role"], "content": message["content"]}
        for message in existing_messages[:-1]
    ]

    if images:
        image_payloads = []
        for image in images:
            try:
                raw = upload_disk_path(image.get("path", "")).read_bytes()
            except (ValueError, OSError):
                raw = b""
            if raw:
                encoded = base64.b64encode(raw).decode("ascii")
                image_payloads.append(
                    {"data_url": f"data:{image.get('mime', 'image/png')};base64,{encoded}"}
                )
        answer = legal_llm.chat(history, content, images=image_payloads)
        trace = [
            {
                "agent": "中国法律专员",
                "role": "多模态问答",
                "summary": content[:60],
                "citations": answer.citations,
                "risk_level": answer.risk_level,
            }
        ]
        assistant_meta = {
            "agent_trace": trace,
            "citations": answer.citations,
            "risk_level": answer.risk_level,
            "source": answer.source,
            "retrieved_sources": answer.retrieved_sources,
        }
        if case_id:
            assistant_meta["case_id"] = case_id
        assistant_message = storage.add_message(
            chat_id,
            "assistant",
            answer.content,
            assistant_meta,
        )
        response = {
            "user_message": user_message,
            "assistant_message": assistant_message,
            "agent_trace": trace,
            "risk_level": answer.risk_level,
            "source": answer.source,
            "retrieved_sources": answer.retrieved_sources,
        }
        if case_id:
            response["case_summary"] = _update_case_summary(
                chat_id, case_id, principal
            )
        return response

    run = orchestrator.run(content, context={"history": history})
    meta = {
        "agent_trace": run.trace,
        "citations": run.citations,
        "risk_level": run.risk_level,
        "retrieved_sources": run.trace[0].get("retrieved_sources", [])
        if run.trace
        else [],
    }
    if case_id:
        meta["case_id"] = case_id
    assistant_message = storage.add_message(chat_id, "assistant", run.final_answer, meta)
    response = {
        "user_message": user_message,
        "assistant_message": assistant_message,
        "agent_trace": run.trace,
        "risk_level": run.risk_level,
        "retrieved_sources": meta["retrieved_sources"],
    }
    if case_id:
        response["case_summary"] = _update_case_summary(chat_id, case_id, principal)
    return response


def _stream_chat(
    chat_id: str,
    content: str,
    case_id: str | None,
    principal: Principal,
):
    user_message = storage.add_message(chat_id, "user", content, None)
    existing_messages = storage.list_messages(chat_id)
    if len(existing_messages) == 1:
        storage.touch_chat(chat_id, title=content[:20])

    history = [
        {"role": message["role"], "content": message["content"]}
        for message in existing_messages[:-1]
    ]
    yield {"type": "user_message", "message": user_message}

    answer_payload: dict | None = None
    for event in legal_llm.chat_stream(history, content):
        if event["type"] in {"delta", "error"}:
            yield event
        elif event["type"] == "done":
            answer_payload = event["answer"]
            break
    if answer_payload is None:
        answer_payload = {
            "content": "生成失败，请稍后重试。",
            "source": "rules",
            "risk_level": "中",
            "citations": [],
            "unverified_citations": [],
            "needs_human_review": True,
            "error": "stream finished without done event",
            "retrieved_sources": [],
        }

    trace = [
        {
            "agent": "中国法律专员",
            "role": "流式问答",
            "summary": content[:60],
            "citations": answer_payload["citations"],
            "risk_level": answer_payload["risk_level"],
        }
    ]
    assistant_meta = {
        "agent_trace": trace,
        "citations": answer_payload["citations"],
        "risk_level": answer_payload["risk_level"],
        "source": answer_payload["source"],
        "retrieved_sources": answer_payload.get("retrieved_sources", []),
    }
    if case_id:
        assistant_meta["case_id"] = case_id
    assistant_message = storage.add_message(
        chat_id,
        "assistant",
        answer_payload["content"],
        assistant_meta,
    )
    response = {
        "user_message": user_message,
        "assistant_message": assistant_message,
        "agent_trace": trace,
        "risk_level": answer_payload["risk_level"],
        "source": answer_payload["source"],
        "retrieved_sources": answer_payload.get("retrieved_sources", []),
    }
    if case_id:
        response["case_summary"] = _update_case_summary(chat_id, case_id, principal)
    yield {"type": "done", "answer": response}


@router.get("/health")
def health():
    return {"status": "ok", "app": "我的法律助手"}


@router.get("/agents")
def list_agents():
    return {"agents": AGENT_CATALOG}


@router.get("/knowledge")
def list_knowledge():
    return {"topics": TOPICS}


@router.post("/chats", status_code=201)
def create_chat(payload: ChatCreate, principal: Principal = Depends(require_principal)):
    return storage.create_chat(payload.title, **_chat_owner(principal))


@router.get("/chats")
def list_chats(principal: Principal = Depends(require_principal)):
    return {"chats": storage.list_chats(**_chat_owner(principal))}


@router.get("/chats/{chat_id}/messages")
def get_messages(chat_id: str, principal: Principal = Depends(require_principal)):
    if not storage.get_chat(chat_id, **_chat_owner(principal)):
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"messages": storage.list_messages(chat_id)}


@router.post("/chats/{chat_id}/messages", status_code=201)
def send_message(
    chat_id: str,
    payload: MessageCreate,
    principal: Principal = Depends(require_principal),
):
    return _run_chat(chat_id, payload.content, payload.case_id, principal)


@router.post("/chats/{chat_id}/messages/stream")
def send_message_stream(
    chat_id: str,
    payload: MessageCreate,
    principal: Principal = Depends(require_principal),
):
    if not storage.get_chat(chat_id, **_chat_owner(principal)):
        raise HTTPException(status_code=404, detail="会话不存在")
    if payload.case_id:
        if not principal.is_user:
            raise HTTPException(status_code=403, detail="访客模式无法关联案件")
        if not storage.get_case(
            payload.case_id,
            principal.tenant_id,
            principal.id,
        ):
            raise HTTPException(status_code=404, detail="关联案件不存在")

    def event_stream():
        for event in _stream_chat(
            chat_id,
            payload.content,
            payload.case_id,
            principal,
        ):
            yield f"data: {json.dumps(event, ensure_ascii=False, separators=(',', ':'))}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/chats/{chat_id}/messages/multipart", status_code=201)
async def send_message_multipart(
    chat_id: str,
    content: str = Form(..., min_length=1, max_length=4000),
    case_id: str | None = Form(default=None),
    images: list[UploadFile] = File(default=[]),
    principal: Principal = Depends(require_principal),
):
    image_metas = [
        await _image_meta_from_upload(principal, chat_id, image)
        for image in (images or [])
        if image and image.filename
    ]
    return _run_chat(
        chat_id,
        content,
        case_id,
        principal,
        images=image_metas or None,
    )


@router.get("/chats/{chat_id}/messages/{message_id}/image/{index}")
def get_chat_image(
    chat_id: str,
    message_id: str,
    index: int,
    principal: Principal = Depends(require_principal),
):
    if not storage.get_chat(chat_id, **_chat_owner(principal)):
        raise HTTPException(status_code=404, detail="会话不存在")
    message = next(
        (
            item
            for item in storage.list_messages(chat_id)
            if str(item.get("id")) == str(message_id)
        ),
        None,
    )
    if message is None:
        raise HTTPException(status_code=404, detail="消息不存在")
    images = (message.get("meta") or {}).get("images") or []
    if index < 0 or index >= len(images):
        raise HTTPException(status_code=404, detail="图片不存在")
    image = images[index]
    try:
        file_path = upload_disk_path(image.get("path", ""))
    except ValueError:
        raise HTTPException(status_code=404, detail="图片不存在")
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="图片不存在")
    return FileResponse(
        file_path,
        media_type=image.get("mime", "image/png"),
    )
