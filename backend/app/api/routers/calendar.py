from fastapi import APIRouter, Depends, HTTPException, status
from app.api import deps
from app.models.user import User
from app.services.storage import write_to_vault, read_from_vault, get_base_path
from app.utils.calendar_helper import to_ics_string, parse_ics_to_dict, generate_uid
from app.core.db import get_session
from sqlmodel import Session
from app.services.acl import check_permission
from fastapi import Request, BackgroundTasks, Response
import os
from pathlib import Path
from pydantic import BaseModel
from typing import List, Optional

router = APIRouter()

class EventBase(BaseModel):
    summary: str
    dtstart: str # ISO format preferred
    dtend: str
    description: Optional[str] = ""
    location: Optional[str] = ""

class EventCreate(EventBase):
    pass

class EventUpdate(EventBase):
    pass

class EventResponse(EventBase):
    uid: str

@router.get("/calendar/events", response_model=List[EventResponse])
async def list_events(
    current_user: User = Depends(deps.get_current_user)
):
    # Scan directory
    user_cal_dir = get_base_path() / str(current_user.id) / "calendar"
    if not user_cal_dir.exists():
        return []

    events = []
    for f in user_cal_dir.glob("*.ics"):
        try:
            content = f.read_text(encoding="utf-8")
            data = parse_ics_to_dict(content)
            if "uid" in data:
                events.append(data)
        except Exception as e:
            print(f"Failed to parse {f}: {e}")
            continue
            
    return events

@router.post("/calendar/events", response_model=EventResponse)
async def create_event(
    event_in: EventCreate,
    current_user: User = Depends(deps.get_current_user)
):
    uid = generate_uid()
    data = event_in.dict()
    data["uid"] = uid
    
    ics_content = to_ics_string(data)
    
    # Save using storage service
    await write_to_vault(str(current_user.id), "calendar", f"{uid}.ics", ics_content)
    
    return data

@router.put("/calendar/events/{uid}", response_model=EventResponse)
async def update_event(
    uid: str,
    event_in: EventUpdate,
    current_user: User = Depends(deps.get_current_user)
):
    # Check existence
    existing = read_from_vault(str(current_user.id), "calendar", f"{uid}.ics")
    if not existing:
        raise HTTPException(status_code=404, detail="Event not found")
        
    data = event_in.dict()
    data["uid"] = uid
    
    ics_content = to_ics_string(data)
    await write_to_vault(str(current_user.id), "calendar", f"{uid}.ics", ics_content)
    
    return data

@router.delete("/calendar/events/{uid}")
async def delete_event(
    uid: str,
    current_user: User = Depends(deps.get_current_user)
):
    # We don't have delete in storage service yet?
    # storage.py doesn't have delete. I should verify or just use Path directly since I know the structure.
    # Safe path is crucial.
    
    from app.services.storage import _get_safe_path
    target_path = _get_safe_path(str(current_user.id), "calendar", f"{uid}.ics")
    
    if target_path.exists():
        os.remove(target_path)
        return {"message": "Deleted"}
    else:
        raise HTTPException(status_code=404, detail="Not found")

@router.put("/dav/{user_id}/calendar/{filename}")
async def put_calendar_event(
    user_id: int,
    filename: str,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user), # Basic or Bearer
    session: Session = Depends(get_session)
):
    # Check if filename is safe? storage service does it.
    
    # Permission Check
    # If user_id != current_user.id, check ACL
    if user_id != current_user.id:
        # Check Share
        # For simplicity, we assume "dav/{user_id}/calendar" is the resource path
        resource = f"/dav/{user_id}/calendar"
        perm = await check_permission(session, current_user, resource)
        if perm not in ["WRITE", "ADMIN"]:
            raise HTTPException(status_code=403, detail="Forbidden")
            
    body = await request.body()
    content = body.decode("utf-8")
    
    await write_to_vault(str(user_id), "calendar", filename, content)
    
    await audit_logger(background_tasks, current_user.id, "calendar.write", request, details=f"Resource: calendar/{filename}")
    
    return Response(status_code=201)

@router.get("/dav/{user_id}/calendar/{filename}")
async def get_calendar_event(
    user_id: int,
    filename: str,
    request: Request,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
     # Permission Check
    if user_id != current_user.id:
        resource = f"/dav/{user_id}/calendar"
        perm = await check_permission(session, current_user, resource)
        if not perm:
             raise HTTPException(status_code=403, detail="Forbidden")

    content = read_from_vault(str(user_id), "calendar", filename)
    if not content:
        raise HTTPException(status_code=404, detail="File not found")
        
    return Response(content=content, media_type="text/calendar")
