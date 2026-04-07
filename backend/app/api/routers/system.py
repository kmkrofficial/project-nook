from fastapi import APIRouter, Depends, HTTPException, Response
from sqlmodel import Session, select, func
from pydantic import BaseModel
from app.core.db import get_session
from app.models.user import User
from app.core.security import get_password_hash, create_access_token
from app.core.config import settings
from app.api import deps
from datetime import timedelta

router = APIRouter()

class SystemStatusResponse(BaseModel):
    initialized: bool
    version: str = "1.0.0"

class SetupRequest(BaseModel):
    email: str
    password: str

class SetupResponse(BaseModel):
    message: str
    access_token: str
    token_type: str = "bearer"

@router.get("/system/status", response_model=SystemStatusResponse)
async def get_system_status(session: Session = Depends(get_session)):
    """Check if the system has been initialized (at least one user exists)."""
    count_statement = select(func.count(User.id))
    user_count = (await session.exec(count_statement)).one()
    
    return SystemStatusResponse(
        initialized=(user_count > 0),
        version="1.0.0"
    )

class StorageMetrics(BaseModel):
    used_bytes: int
    total_bytes: int
    used_formatted: str
    total_formatted: str

class UpcomingEvent(BaseModel):
    uid: str
    title: str
    start: str
    
class SystemMetrics(BaseModel):
    health: str  # "operational" | "degraded" | "down"
    storage: StorageMetrics
    upcoming_events: list[UpcomingEvent]
    active_sessions: int
    user_count: int = 0

def format_bytes(size: int) -> str:
    """Format bytes to human readable string."""
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if size < 1024:
            return f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} PB"

@router.get("/system/metrics", response_model=SystemMetrics)
async def get_system_metrics(
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    """Get system metrics for dashboard widgets."""
    import os
    from pathlib import Path
    from app.services.storage import get_base_path
    
    # Storage metrics - calculate vault size
    vault_path = get_base_path()
    used_bytes = 0
    if vault_path.exists():
        for f in vault_path.rglob("*"):
            if f.is_file():
                used_bytes += f.stat().st_size
    
    # Assume 5GB quota for now (could be configurable)
    total_bytes = 5 * 1024 * 1024 * 1024  # 5 GB
    
    storage = StorageMetrics(
        used_bytes=used_bytes,
        total_bytes=total_bytes,
        used_formatted=format_bytes(used_bytes),
        total_formatted=format_bytes(total_bytes)
    )
    
    # Upcoming events - get next 3 from user's calendar
    upcoming_events = []
    user_cal_dir = vault_path / str(current_user.id) / "calendar"
    if user_cal_dir.exists():
        from datetime import datetime
        from app.utils.calendar_helper import parse_ics_to_dict
        
        events_with_dates = []
        for f in user_cal_dir.glob("*.ics"):
            try:
                content = f.read_text(encoding="utf-8")
                data = parse_ics_to_dict(content)
                if "uid" in data and "dtstart" in data:
                    # Parse dtstart for sorting
                    try:
                        dt = datetime.fromisoformat(data["dtstart"].replace("Z", "+00:00"))
                        if dt > datetime.now(dt.tzinfo):  # Future events only
                            events_with_dates.append({
                                "uid": data["uid"],
                                "title": data.get("summary", "Untitled"),
                                "start": data["dtstart"],
                                "dt": dt
                            })
                    except:
                        pass
            except:
                continue
        
        # Sort by date and take first 3
        events_with_dates.sort(key=lambda x: x["dt"])
        for ev in events_with_dates[:3]:
            upcoming_events.append(UpcomingEvent(
                uid=ev["uid"],
                title=ev["title"],
                start=ev["start"]
            ))
    
    # Active sessions
    from app.models.session import UserSession
    active_sessions = 0
    if current_user:
         # Count sessions for this user or all users if superadmin?
         # Dashboard usually shows "My Active Sessions" or "System Active Sessions" depending on context.
         # The metrics model implies system-wide for admins or user-specific?
         # Given it's "System Metrics", let's do all for admin, user's for user.
         if current_user.is_superuser:
            count_statement = select(func.count(UserSession.id))
            active_sessions = (await session.exec(count_statement)).one()
         else:
            count_statement = select(func.count(UserSession.id)).where(UserSession.user_id == current_user.id)
            active_sessions = (await session.exec(count_statement)).one()
    
    # User Count
    user_count = 0
    if current_user.is_superuser:
        count_statement = select(func.count(User.id))
        user_count = (await session.exec(count_statement)).one()
    
    return SystemMetrics(
        health="operational",
        storage=storage,
        upcoming_events=upcoming_events,
        active_sessions=active_sessions,
        user_count=user_count
    )

@router.post("/system/setup", response_model=SetupResponse)
async def setup_system(
    setup_data: SetupRequest,
    response: Response,
    session: Session = Depends(get_session)
):
    """
    Initialize the system by creating the first (Owner/SuperAdmin) user.
    This endpoint only works if no users exist.
    """
    # Check if already initialized
    count_statement = select(func.count(User.id))
    user_count = (await session.exec(count_statement)).one()
    
    if user_count > 0:
        raise HTTPException(
            status_code=400, 
            detail="System is already initialized. Use /auth/login instead."
        )
    
    # Check if email already exists (edge case)
    existing = await session.exec(select(User).where(User.email == setup_data.email))
    if existing.first():
        raise HTTPException(status_code=400, detail="Email already registered")
    
    # Create the Owner user
    user = User(
        email=setup_data.email,
        hashed_password=get_password_hash(setup_data.password),
        is_active=True,
        is_superuser=True  # First user is always superuser/owner
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    
    # Generate access token for auto-login
    access_token = create_access_token(
        subject=str(user.id),
        expires_delta=timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES) if hasattr(settings, 'ACCESS_TOKEN_EXPIRE_MINUTES') else timedelta(minutes=30)
    )
    
    # Set cookie for browser clients
    response.set_cookie(
        key="access_token",
        value=access_token,
        httponly=True,
        secure=False,  # TODO: Set True in production with HTTPS
        samesite="lax",
        max_age=60 * 60 * 24 * 7  # 7 days
    )
    
    return SetupResponse(
        message="System initialized successfully. Owner account created.",
        access_token=access_token
    )
