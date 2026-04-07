from fastapi import Depends, HTTPException, status, Security, Response, Request, Cookie
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from typing import Annotated, Optional
from app.core.config import settings
from sqlmodel import select, Session  # We need Session to query user
from app.core.db import engine # Getting session is async. This dependency needs to be async.
from app.core.security import verify_password
from app.models.user import User
from app.core.db import get_session

from fastapi.security import OAuth2PasswordBearer
from fastapi import Response
from app.core.security import decode_token, create_access_token
from datetime import datetime, timedelta, timezone

# Auto error False so we can fallback
reusable_oauth2 = OAuth2PasswordBearer(
    tokenUrl=f"/api/v1/auth/token",
    auto_error=False
)
security = HTTPBasic(auto_error=False)

from sqlalchemy.orm import selectinload

from fastapi import Cookie, Request

async def get_current_user(
    session: Annotated[Session, Depends(get_session)],
    response: Response,
    request: Request,
    token: Annotated[Optional[str], Depends(reusable_oauth2)] = None,
    cookie_token: Annotated[Optional[str], Cookie(alias="access_token")] = None,
    basic_credentials: Annotated[Optional[HTTPBasicCredentials], Security(security)] = None,
) -> User:
    user = None
    
    # Prioritize Bearer Token, then Cookie
    jwt_token = token or cookie_token

    # 1. Try JWT (Bearer or Cookie)
    if jwt_token:
        payload = decode_token(jwt_token)
        if payload:
            email = payload.get("sub")
            if email:
                # Sliding Window Logic
                exp = payload.get("exp")
                if exp:
                    now = datetime.now(timezone.utc).timestamp()
                    # If less than 50% of token lifetime remains, mint a new token
                    refresh_threshold = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60 * 0.5
                    if exp - now < refresh_threshold:
                        # Mint new token
                        new_token = create_access_token(subject=email)
                        # Set header (useful for API clients)
                        response.headers["X-New-Token"] = new_token
                        # Set Cookie (critical for Browser/Frontend)
                        response.set_cookie(
                            key="access_token", 
                            value=new_token, 
                            httponly=True, 
                            secure=False, # TODO: True in prod
                            max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
                        )
                
                # Eager load settings to avoid MissingGreenlet
                user = await session.exec(
                    select(User).where(User.email == email).options(selectinload(User.settings))
                )
                user = user.first()

    # 2. Key/Basic Auth Fallback (if no JWT or invalid JWT)
    if not user and basic_credentials:
        # Check User Password
        # Eager load settings here too
        result = await session.exec(
            select(User)
            .where(User.email == basic_credentials.username)
            .options(selectinload(User.settings))
        )
        user = result.first()
        
        if user:
            if not verify_password(basic_credentials.password, user.hashed_password):
                # Check App Tokens fallback
                from app.models.auth import AppToken
                result_tokens = await session.exec(select(AppToken).where(AppToken.user_id == user.id))
                tokens = result_tokens.all()
                token_match = None
                
                for t in tokens:
                    if verify_password(basic_credentials.password, t.hashed_token):
                        token_match = t
                        break
                
                if token_match:
                     # Update last_used_at
                    token_match.last_used_at = datetime.utcnow()
                    session.add(token_match)
                    await session.commit()
                else:
                    # Invalid password and no matching token
                    # We continue to let it fail below if user is None or not authenticated
                    user = None
            # else user matches password, so user is valid
        # else user not found, so user is None

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated",
            headers={"WWW-Authenticate": "Bearer, Basic"},
        )
        
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    return user
