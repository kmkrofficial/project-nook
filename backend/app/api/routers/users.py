from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Request
from sqlmodel import Session, select
from app.core.db import get_session
from app.models.user import User, UserRead, UserUpdate
from typing import List
from app.api import deps
from app.middleware.audit import audit_logger

router = APIRouter()

@router.get("/users", response_model=List[UserRead])
async def read_users(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not enough permissions")
    
    users = (await session.exec(select(User).offset(skip).limit(limit))).all()
    return users

@router.post("/users", response_model=UserRead)
async def create_user(
    user_in: UserUpdate, # Reusing update model or create specific one
    background_tasks: BackgroundTasks,
    request: Request,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    # Check email
    existing = (await session.exec(select(User).where(User.email == user_in.email))).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")
        
    from app.core.security import get_password_hash
    # Default password if not provided? Or require it.
    password = user_in.password or "changeme"
    
    user = User(
        email=user_in.email,
        hashed_password=get_password_hash(password),
        is_active=True,
        is_superuser=False, # Default to false
        # Role handling TODO
    )
    
    session.add(user)
    await session.commit()
    # Eager load settings for response model
    from sqlalchemy.orm import selectinload
    user = (await session.exec(
        select(User).where(User.id == user.id).options(selectinload(User.settings))
    )).one()
    
    await audit_logger(background_tasks, current_user.id, "CREATE_USER", request, details=f"Created {user.email}")
    return user

@router.patch("/users/{user_id}", response_model=UserRead)
async def update_user(
    user_id: int,
    user_in: UserUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Not enough permissions")
        
    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    if user_in.email:
        # Check uniqueness
        existing = (await session.exec(select(User).where(User.email == user_in.email))).first()
        if existing and existing.id != user_id:
             raise HTTPException(status_code=400, detail="Email taken")
        user.email = user_in.email
        
    if user_in.password:
        from app.core.security import get_password_hash
        user.hashed_password = get_password_hash(user_in.password)
        
    # TODO: Update Role/Permissions
    
    session.add(user)
    await session.commit()
    # Eager load settings for response model
    from sqlalchemy.orm import selectinload
    user = (await session.exec(
        select(User).where(User.id == user.id).options(selectinload(User.settings))
    )).one()
    
    await audit_logger(background_tasks, current_user.id, "UPDATE_USER", request, details=f"Updated {user.email}")
    return user

@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    if not current_user.is_superuser:
         raise HTTPException(status_code=403, detail="Not enough permissions")

    user = await session.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
        
    # Critical Protection: Last Survivor
    if user.is_superuser:
        from sqlmodel import func
        # Count superusers
        count = (await session.exec(select(func.count(User.id)).where(User.is_superuser == True))).one()
        if count <= 1:
            raise HTTPException(status_code=400, detail="Cannot delete the last Super Admin.")
        
    await session.delete(user)
    await session.commit()
    
    # Audit Log
    await audit_logger(
        background_tasks, 
        current_user.id, 
        "DELETE_USER", 
        request, 
        details=f"Target: {user.email}"
    )
    
    return {"message": "User deleted"}

@router.get("/users/me", response_model=UserRead)
async def read_user_me(
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    # Ensure settings are loaded or created default
    if not current_user.settings:
        from app.models.user import UserSettings
        current_user.settings = UserSettings(user_id=current_user.id)
        session.add(current_user.settings)
        await session.commit()
        await session.refresh(current_user)
        
    return current_user

@router.patch("/users/me", response_model=UserRead)
async def update_user_me(
    user_in: UserUpdate,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    if user_in.email:
        # Check uniqueness
        existing_user = session.exec(select(User).where(User.email == user_in.email)).first()
        if existing_user and existing_user.id != current_user.id:
            raise HTTPException(status_code=400, detail="Email already taken")
        current_user.email = user_in.email

    if user_in.password:
        from app.core.security import get_password_hash
        current_user.hashed_password = get_password_hash(user_in.password)

    if user_in.theme or user_in.language:
        if not current_user.settings:
             from app.models.user import UserSettings
             current_user.settings = UserSettings(user_id=current_user.id)
        
        if user_in.theme:
            current_user.settings.theme = user_in.theme
        if user_in.language:
            current_user.settings.language = user_in.language
        
        session.add(current_user.settings)

    session.add(current_user)
    await session.commit()
    await session.refresh(current_user)
    
    # Audit Log
    await audit_logger(
        background_tasks, 
        current_user.id, 
        "UPDATE_PROFILE", 
        request
    )

    return current_user
