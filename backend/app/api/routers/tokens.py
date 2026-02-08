from fastapi import APIRouter, Depends, HTTPException
from app.api import deps
from app.models.user import User
from app.models.auth import AppToken
from app.core.security import get_password_hash
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlmodel import select
from pydantic import BaseModel
import secrets
from typing import List, Optional
from datetime import datetime

router = APIRouter()

class AppTokenCreate(BaseModel):
    description: str = "Dav Client"

class AppTokenResponse(BaseModel):
    id: int
    description: str
    created_at: datetime
    # Token is only returned once upon creation
    token: Optional[str] = None
    last_used_at: Optional[datetime] = None

@router.get("/tokens", response_model=List[AppTokenResponse])
async def list_tokens(
    current_user: User = Depends(deps.get_current_user),
    session: AsyncSession = Depends(deps.get_session)
):
    """List all app tokens."""
    statement = select(AppToken).where(AppToken.user_id == current_user.id)
    results = await session.execute(statement)
    tokens = results.scalars().all()
    return tokens

@router.post("/tokens", response_model=AppTokenResponse)
async def create_token(
    token_in: AppTokenCreate,
    current_user: User = Depends(deps.get_current_user),
    session: AsyncSession = Depends(deps.get_session)
):
    """Generate a new app token."""
    # Generate random token
    raw_token = f"nook_{secrets.token_hex(16)}"
    
    db_token = AppToken(
        user_id=current_user.id,
        description=token_in.description,
        hashed_token=get_password_hash(raw_token)
    )
    session.add(db_token)
    await session.commit()
    await session.refresh(db_token)
    
    # Return raw token only this one time
    response = AppTokenResponse(
        id=db_token.id,
        description=db_token.description,
        created_at=db_token.created_at,
        token=raw_token,
        last_used_at=db_token.last_used_at
    )
    return response

@router.delete("/tokens/{token_id}")
async def delete_token(
    token_id: int,
    current_user: User = Depends(deps.get_current_user),
    session: AsyncSession = Depends(deps.get_session)
):
    """Revoke an app token."""
    statement = select(AppToken).where(
        AppToken.id == token_id,
        AppToken.user_id == current_user.id
    )
    result = await session.execute(statement)
    token_obj = result.scalar_one_or_none()
    
    if not token_obj:
        raise HTTPException(status_code=404, detail="Token not found")
    
    await session.delete(token_obj)
    await session.commit()
    return {"message": "Token revoked"}
