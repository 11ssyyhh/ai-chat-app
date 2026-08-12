import json

from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app import rag as knowledge_rag
from app.legal_llm import SKILLS, chat, chat_stream, generate_document, summarize
from app.skills import load_manifests


router = APIRouter(prefix="/api/legal")


class MessageItem(BaseModel):
    role: str = Field(pattern="^(user|assistant|system)$")
    content: str = Field(min_length=1, max_length=4000)


class AskBody(BaseModel):
    history: list[MessageItem] = []
    question: str = Field(min_length=1, max_length=4000)


class SummaryBody(BaseModel):
    messages: list[MessageItem] = Field(min_length=1, max_length=30)


class DocumentBody(BaseModel):
    skill: str = Field(min_length=1, max_length=40)
    doc_type: str = Field(min_length=1, max_length=80)
    summary: dict = {}


class RetrieveBody(BaseModel):
    query: str = Field(min_length=1, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=20)


@router.get("/skills")
def list_skills():
    return {"skills": SKILLS}


@router.get("/skills/manifests")
def skill_manifests():
    return {"manifests": load_manifests()}


@router.post("/ask")
def ask(payload: AskBody):
    history = [item.model_dump() for item in payload.history]
    answer = chat(history, payload.question)
    return {
        "answer": answer.content,
        "source": answer.source,
        "risk_level": answer.risk_level,
        "citations": answer.citations,
        "unverified_citations": answer.unverified_citations,
        "needs_human_review": answer.needs_human_review,
        "error": answer.error,
        "retrieved_sources": answer.retrieved_sources,
    }


@router.post("/retrieve")
def retrieve(payload: RetrieveBody):
    chunks = knowledge_rag.retrieve(payload.query, payload.top_k)
    return {"chunks": chunks}


@router.post("/ask/stream")
def ask_stream(payload: AskBody):
    history = [item.model_dump() for item in payload.history]

    def event_stream():
        for event in chat_stream(history, payload.question):
            yield f"data: {json.dumps(event, ensure_ascii=False, separators=(',', ':'))}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post("/summary")
def case_summary(payload: SummaryBody):
    messages = [item.model_dump() for item in payload.messages]
    return summarize(messages)


@router.post("/documents")
def documents(payload: DocumentBody):
    answer = generate_document(payload.skill, payload.summary, payload.doc_type)
    return {
        "content": answer.content,
        "source": answer.source,
        "risk_level": answer.risk_level,
        "citations": answer.citations,
        "unverified_citations": answer.unverified_citations,
        "needs_human_review": answer.needs_human_review,
        "error": answer.error,
    }
