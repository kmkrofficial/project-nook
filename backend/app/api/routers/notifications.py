"""Notifications and reminders service."""
from fastapi import APIRouter, Depends, Query
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path
from app.utils.calendar_helper import parse_ics_to_dict
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, timedelta

router = APIRouter()


class Reminder(BaseModel):
    uid: str
    summary: str
    dtstart: str
    minutes_until: int
    location: Optional[str] = ""


@router.get("/notifications/upcoming", response_model=List[Reminder])
async def get_upcoming_reminders(
    minutes: int = Query(default=60, ge=1, le=10080, description="Lookahead window in minutes"),
    current_user: User = Depends(deps.get_current_user),
):
    """Get events starting within the next N minutes (default 60)."""
    cal_dir = get_base_path() / str(current_user.id) / "calendar"
    if not cal_dir.exists():
        return []

    now = datetime.now()
    window_end = now + timedelta(minutes=minutes)
    reminders: List[Reminder] = []

    for f in cal_dir.glob("*.ics"):
        try:
            content = f.read_text(encoding="utf-8")
            data = parse_ics_to_dict(content)
            dtstart_str = data.get("dtstart")
            if not dtstart_str:
                continue
            
            try:
                dtstart = datetime.fromisoformat(dtstart_str)
            except (ValueError, TypeError):
                continue

            if now <= dtstart <= window_end:
                mins_until = int((dtstart - now).total_seconds() / 60)
                reminders.append(
                    Reminder(
                        uid=data.get("uid", f.stem),
                        summary=data.get("summary", "Untitled"),
                        dtstart=dtstart_str,
                        minutes_until=mins_until,
                        location=data.get("location", ""),
                    )
                )
        except Exception:
            continue

    reminders.sort(key=lambda r: r.minutes_until)
    return reminders


@router.get("/notifications/today", response_model=List[Reminder])
async def get_today_events(
    current_user: User = Depends(deps.get_current_user),
):
    """Get all events for today."""
    cal_dir = get_base_path() / str(current_user.id) / "calendar"
    if not cal_dir.exists():
        return []

    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    today_end = today_start + timedelta(days=1)
    reminders: List[Reminder] = []

    for f in cal_dir.glob("*.ics"):
        try:
            content = f.read_text(encoding="utf-8")
            data = parse_ics_to_dict(content)
            dtstart_str = data.get("dtstart")
            if not dtstart_str:
                continue
            
            try:
                dtstart = datetime.fromisoformat(dtstart_str)
            except (ValueError, TypeError):
                continue

            if today_start <= dtstart < today_end:
                mins_until = max(0, int((dtstart - now).total_seconds() / 60))
                reminders.append(
                    Reminder(
                        uid=data.get("uid", f.stem),
                        summary=data.get("summary", "Untitled"),
                        dtstart=dtstart_str,
                        minutes_until=mins_until,
                        location=data.get("location", ""),
                    )
                )
        except Exception:
            continue

    reminders.sort(key=lambda r: r.minutes_until)
    return reminders
