from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import hash_token, issue_refresh_token, make_access_token
from app.core.db import get_session
from app.core.models import RefreshToken, utcnow
from app.core.schemas import LinkRequest, RefreshRequest, TokenPair
from app.core.services.users import consume_link_code

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/link", response_model=TokenPair)
async def link(body: LinkRequest, session: AsyncSession = Depends(get_session)):
    """Botdagi /link kodi orqali mobil ilovani hisobga ulaydi."""
    user = await consume_link_code(session, body.code)
    if user is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Kod noto'g'ri yoki muddati o'tgan")
    refresh = await issue_refresh_token(session, user.id, body.device_name)
    return TokenPair(access_token=make_access_token(user.id), refresh_token=refresh)


@router.post("/refresh", response_model=TokenPair)
async def refresh(body: RefreshRequest, session: AsyncSession = Depends(get_session)):
    rt = (await session.execute(
        select(RefreshToken).where(RefreshToken.token_hash == hash_token(body.refresh_token))
    )).scalar_one_or_none()
    if rt is None or rt.revoked_at is not None or rt.expires_at < utcnow():
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Refresh token yaroqsiz")
    return TokenPair(access_token=make_access_token(rt.user_id), refresh_token=body.refresh_token)
