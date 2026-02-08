from fastapi import Request, BackgroundTasks
from app.models.auth import AuditLog
from app.core.db import get_session, engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker
from datetime import datetime

async def log_audit_event_background(user_id: int, action: str, details: str, ip: str):
    # Create a new session for the background task
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        audit = AuditLog(
            user_id=user_id,
            action=action,
            details=details,
            ip_address=ip,
            timestamp=datetime.utcnow()
        )
        session.add(audit)
        await session.commit()

async def audit_logger(
    background_tasks: BackgroundTasks,
    user_id: int,
    action: str,
    request: Request,
    details: str = None
):
    """
    Helper to schedule audit log.
    Usage: await audit_logger(bg_tasks, user.id, "LOGIN", request)
    """
    ip = request.client.host if request.client else "unknown"
    background_tasks.add_task(log_audit_event_background, user_id, action, details or "", ip)
