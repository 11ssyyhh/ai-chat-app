import hashlib
import hmac
import logging
import re
import secrets
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings


logger = logging.getLogger(__name__)

_fallback_jwt_secret = secrets.token_hex(32)
_jwt_secret_warned = False


def _jwt_secret() -> str:
    global _jwt_secret_warned
    if not settings.jwt_secret and not _jwt_secret_warned:
        _jwt_secret_warned = True
        logger.warning("MY_LEGAL_JWT_SECRET 未配置，正在使用进程级临时密钥，重启后令牌失效")
    return settings.jwt_secret or _fallback_jwt_secret


@dataclass(frozen=True)
class Principal:
    id: str
    tenant_id: str | None
    role: str

    @property
    def is_user(self) -> bool:
        return self.role == "user"


def normalize_phone(raw: str) -> str:
    digits = re.sub(r"\D", "", raw or "")
    if not re.fullmatch(r"1[3-9]\d{9}", digits):
        raise HTTPException(status_code=400, detail="手机号格式不正确")
    return digits


def mask_phone(phone: str) -> str:
    if len(phone) != 11:
        return phone
    return f"{phone[:3]}****{phone[-4:]}"


def generate_otp_code() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def otp_digest(phone: str, code: str) -> str:
    secret = _jwt_secret()
    message = f"{phone}:{code}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def phone_digest(phone: str) -> str:
    secret = _jwt_secret()
    return hmac.new(secret.encode("utf-8"), phone.encode("utf-8"), hashlib.sha256).hexdigest()


def create_token(
    sub: str,
    tenant_id: str | None,
    role: str,
    expires_minutes: int | None = None,
    extra: dict | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    minutes = expires_minutes or settings.jwt_expire_minutes
    payload = {
        "sub": sub,
        "tid": tenant_id,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
    }
    if extra:
        payload.update(extra)
    return jwt.encode(payload, _jwt_secret(), algorithm="HS256")


def decode_token(token: str) -> dict:
    return jwt.decode(token, _jwt_secret(), algorithms=["HS256"])


bearer_scheme = HTTPBearer(auto_error=False)


def get_optional_principal(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> Principal | None:
    if credentials is None:
        return None
    try:
        payload = decode_token(credentials.credentials)
    except jwt.PyJWTError:
        return None
    role = payload.get("role")
    if role not in {"user", "guest"}:
        return None
    return Principal(
        id=payload.get("sub", ""),
        tenant_id=payload.get("tid"),
        role=role,
    )


def require_principal(
    principal: Principal | None = Depends(get_optional_principal),
) -> Principal:
    if principal is None:
        raise HTTPException(status_code=401, detail="请先登录或进入访客模式")
    return principal


def require_user(
    principal: Principal | None = Depends(get_optional_principal),
) -> Principal:
    if principal is None:
        raise HTTPException(status_code=401, detail="请先登录")
    if not principal.is_user:
        raise HTTPException(status_code=403, detail="访客模式无法访问该功能，请登录后重试")
    return principal
