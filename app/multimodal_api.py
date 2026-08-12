import base64
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import Response
from pydantic import BaseModel, Field

from app import multimodal


router = APIRouter(prefix="/api/multimodal")


class TTSBody(BaseModel):
    text: str = Field(min_length=1, max_length=4000)


IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".gif"}
AUDIO_EXTENSIONS = {".mp3", ".wav", ".m4a", ".ogg", ".aac", ".flac", ".webm"}

_MIME = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".aac": "audio/aac",
    ".flac": "audio/flac",
    ".webm": "audio/webm",
}


def _mime(extension: str) -> str:
    return _MIME.get(extension, "application/octet-stream")


@router.get("/status")
def status():
    return multimodal.capability_status()


@router.post("/vision/analyze")
async def vision_analyze(file: UploadFile = File(...)):
    original = Path(file.filename or "").name
    extension = Path(original).suffix.lower()
    if extension not in IMAGE_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持图片文件")
    content = await file.read()
    if len(content) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="图片不能超过 10MB")
    data_url = (
        f"data:{_mime(extension)};base64,"
        + base64.b64encode(content).decode("ascii")
    )
    return multimodal.analyze_image(data_url, original, _mime(extension))


@router.post("/audio/transcribe")
async def audio_transcribe(file: UploadFile = File(...)):
    original = Path(file.filename or "").name
    extension = Path(original).suffix.lower()
    if extension not in AUDIO_EXTENSIONS:
        raise HTTPException(status_code=400, detail="仅支持音频文件")
    content = await file.read()
    if len(content) > 20 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="音频不能超过 20MB")
    return multimodal.transcribe_audio(content, original, _mime(extension))


@router.post("/tts")
def tts(payload: TTSBody):
    content, media_type, error = multimodal.synthesize_speech(payload.text)
    if error:
        raise HTTPException(status_code=400, detail=error)
    return Response(content=content, media_type=media_type or "audio/mpeg")
