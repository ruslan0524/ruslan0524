import hashlib
import secrets
import uuid
from datetime import timedelta

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.db import get_session
from app.core.models import RefreshToken, User, utcnow

bearer = HTTPBearer(auto_error=False)


def make_access_token(user_id: uuid.UUID) -> str:
    now = utcnow()
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(minutes=settings.access_ttl_min)}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue_refresh_token(session: AsyncSession, user_id: uuid.UUID, device_name: str | None) -> str:
    token = secrets.token_urlsafe(32)
    session.add(RefreshToken(
        user_id=user_id, token_hash=hash_token(token), device_name=device_name,
        expires_at=utcnow() + timedelta(days=settings.refresh_ttl_days),
    ))
    await session.commit()
    return token


async def current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(bearer),
    session: AsyncSession = Depends(get_session),
) -> User:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Token yaroqsiz yoki yo'q")
    if creds is None:
        raise unauthorized
    try:
        payload = jwt.decode(creds.credentials, settings.jwt_secret, algorithms=["HS256"])
        user = await session.get(User, uuid.UUID(payload["sub"]))
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized
    if user is None:
        raise unauthorized
    return user
