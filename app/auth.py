import hmac
import logging
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app import storage
from app.config import settings
from app.security import (
    create_token,
    generate_otp_code,
    mask_phone,
    normalize_phone,
    otp_digest,
    phone_digest,
    require_user,
    Principal,
)


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/auth", tags=["auth"])


class CodeRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=20)


class VerifyRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=20)
    code: str = Field(min_length=6, max_length=6)


class PhoneLoginRequest(BaseModel):
    phone: str = Field(min_length=1, max_length=20)


def user_public(user: dict) -> dict:
    return {
        "id": user["id"],
        "phone": mask_phone(user["phone"]),
        "name": user.get("name", ""),
        "trust_level": user.get("trust_level", "实名"),
        "created_at": user.get("created_at"),
    }


def _issue_user_session(phone: str) -> dict:
    user = storage.get_user_by_phone(phone)
    if user is None:
        tenant = storage.get_or_create_tenant(f"个人空间-{mask_phone(phone)}")
        user = storage.create_user(tenant["id"], phone, phone_digest(phone))
    token = create_token(user["id"], user["tenant_id"], "user")
    return {
        "token": token,
        "user": user_public(user),
        "tenant": {"id": user["tenant_id"]},
        "trust_level": user.get("trust_level", "实名"),
    }


@router.post("/code")
def request_code(payload: CodeRequest):
    phone = normalize_phone(payload.phone)
    now = datetime.now(timezone.utc)
    latest = storage.latest_verification_code(phone)
    if latest:
        last_sent = datetime.fromisoformat(latest["created_at"])
        if now - last_sent < timedelta(seconds=settings.otp_cooldown_seconds):
            raise HTTPException(status_code=429, detail="发送过于频繁，请稍后再试")
    since = (now - timedelta(hours=1)).isoformat(timespec="seconds")
    if storage.count_verification_codes_since(phone, since) >= 5:
        raise HTTPException(status_code=429, detail="今日验证码次数过多，请稍后再试")

    code = generate_otp_code()
    expires_at = (now + timedelta(seconds=settings.otp_expire_seconds)).isoformat(timespec="seconds")
    storage.create_verification_code(phone, otp_digest(phone, code), expires_at, "login")
    logger.info("验证码已发送到 %s", mask_phone(phone))
    if settings.otp_debug:
        logger.info("调试验证码 %s: %s", mask_phone(phone), code)

    result = {
        "message": "验证码已发送",
        "expires_in": settings.otp_expire_seconds,
        "phone": mask_phone(phone),
    }
    if settings.otp_debug:
        result["debug_code"] = code
    return result


@router.post("/verify")
def verify_code(payload: VerifyRequest):
    phone = normalize_phone(payload.phone)
    record = storage.latest_verification_code(phone)
    if record is None:
        raise HTTPException(status_code=400, detail="验证码无效或已过期")
    if record["consumed_at"]:
        raise HTTPException(status_code=400, detail="验证码已使用")
    expires_at = datetime.fromisoformat(record["expires_at"])
    if datetime.now(timezone.utc) > expires_at:
        raise HTTPException(status_code=400, detail="验证码已过期")
    if record["attempts"] >= 5:
        raise HTTPException(status_code=400, detail="验证码错误次数过多，请重新获取")
    if not hmac.compare_digest(otp_digest(phone, payload.code), record["code_hash"]):
        storage.increment_verification_code_attempts(record["id"])
        raise HTTPException(status_code=400, detail="验证码错误")

    storage.mark_verification_code_consumed(record["id"])
    return _issue_user_session(phone)


@router.post("/phone-login")
def phone_login(payload: PhoneLoginRequest):
    phone = normalize_phone(payload.phone)
    return _issue_user_session(phone)


@router.get("/me")
def me(principal: Principal = Depends(require_user)):
    user = storage.get_user(principal.id)
    if user is None:
        raise HTTPException(status_code=401, detail="登录状态已失效")
    return {"user": user_public(user)}


@router.post("/guest")
def guest_session():
    guest_id = uuid.uuid4().hex
    token = create_token(
        sub=f"guest:{guest_id}",
        tenant_id=None,
        role="guest",
        expires_minutes=settings.guest_expire_minutes,
    )
    return {
        "token": token,
        "role": "guest",
        "expires_in": settings.guest_expire_minutes * 60,
    }
