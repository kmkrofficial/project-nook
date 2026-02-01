from fastapi import Depends, HTTPException, status, Security
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from typing import Annotated
from sqlmodel import select, Session  # We need Session to query user
from app.core.db import engine # Getting session is async. This dependency needs to be async.
from app.core.security import verify_password
from app.models.user import User
from app.core.db import get_session

security = HTTPBasic()

async def get_current_user(
    credentials: Annotated[HTTPBasicCredentials, Security(security)],
    session: Annotated[Session, Depends(get_session)] # Use session dependency
) -> User:
    # Query user by email (username)
    # Since we use async session, we need to await execution.
    # Note: get_session yields an AsyncSession.
    
    # We are looking up user by 'username' which in Basic Auth is usually email for us.
    result = await session.exec(select(User).where(User.email == credentials.username))
    user = result.first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Basic"},
        )
        
    if not verify_password(credentials.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Basic"},
        )
        
    if not user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
        
    return user
