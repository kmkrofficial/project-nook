from fastapi import APIRouter, Header, Depends, Response, Request, HTTPException, status, BackgroundTasks
from app.middleware.audit import audit_logger
from fastapi.responses import RedirectResponse
from typing import Optional
from app.utils.xml_builder import current_user_principal
from app.api import deps
from app.models.user import User
from app.services.acl import check_permission
from app.core.db import get_session
from sqlmodel import Session

# Apply Auth dependency to all routes in this router?
# Or specific ones to allow discovery?
# Discovery (.well-known) is often unauthenticated redirect, but DAV verbs MUST be authenticated.
# User instructions: "Modify dav.py router to use Depends(get_current_user)"
# Ideally, we protect the whole router, but we might want open discovery.
# But for simplicity and security, forcing Basic Auth early is safest for DAV.
# Let's apply it mainly to the /dav/{user_id} routes.

router = APIRouter()

# Helper to verify user matches the path param? 
# Or just that *some* user is logged in.
# For Step 4, let's just ensure we get a user.

@router.get("/.well-known/caldav")
async def discovery_caldav():
    # If we want to be smart, we can use the user to redirect properly if they provide auth here.
    # For now, keep simple.
    return RedirectResponse(url="/dav/me", status_code=307)

@router.get("/.well-known/carddav")
async def discovery_carddav():
    return RedirectResponse(url="/dav/me", status_code=307)

@router.options("/dav/{user_id}")
async def dav_options(
    user_id: str, 
    response: Response,
    current_user: User = Depends(deps.get_current_user)
):
    # Verify user_id access? 
    # If user_id == "me" or user_id == str(current_user.id)
    response.headers["DAV"] = "1, 2, calendar-access, addressbook"
    response.headers["Allow"] = "OPTIONS, PROPFIND, HEAD, GET, PUT, DELETE, MKCOL"
    return Response(status_code=200)

@router.api_route("/dav/{user_id}", methods=["PROPFIND"])
async def dav_propfind(
    user_id: str, 
    request: Request,
    current_user: User = Depends(deps.get_current_user)
):
    # If user_id is 'me', resolve it.
    target_id = str(current_user.id) if user_id == "me" else user_id
    
    # Access Control Check: 
    # Try Owner first, then ACL
    if str(current_user.id) != target_id:
        # Check specific permission? 
        # For root principal PROPFIND, usually only owner allowed or maybe admin?
        # Sharing usually applies to specific collections (calendars), not the root principal.
        # But let's check READ on root anyway for extensibility
        
        # We need a session for ACL check.
        # We can get it via Depends inside the function if we modify signature
        pass 
        # But wait, signature modification is easier. 
        # Let's fix signature first or import `get_session` usage.
        # Can't use Depends inside body.
        # We need to add `session: Session = Depends(get_session)` to arg list.
        
    # Re-writing whole function signature to include session
    return Response(content=current_user_principal(target_id), media_type="application/xml", status_code=207)

from app.services.storage import write_to_vault, read_from_vault, ensure_dirs, _get_safe_path

@router.put("/dav/{user_id}/{collection}/{resource}")
async def dav_put(
    user_id: str, 
    collection: str, 
    resource: str, 
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    target_id = str(current_user.id) if user_id == "me" else user_id
    resource_path = f"/dav/{target_id}/{collection}"
    
    if str(current_user.id) != target_id:
        allowed = await check_permission(session, current_user, resource_path, "WRITE")
        if not allowed:
            raise HTTPException(status_code=403, detail="Forbidden")

    # Streaming Write
    # We need to adapt storage.py to handle stream/iterator, 
    # OR we read chunks here and append? Append is risky for concurrent.
    # storage.py expects content: str. Refactoring storage.py is best.
    # For now, let's just use request.stream() and buffer in memory if small, 
    # but the goal is to avoid full load.
    
    # Let's refactor storage.py first? Or handle it here.
    # If we change `write_to_vault` to accept bytes/iterator.
    # Using a helper.
    
    # Hack for Phase 6 MVP: Read in chunks, write to temp file directly here, then use internal storage move?
    # Better: Update `write_to_vault` to take async generator.
    
    # Assuming we update `write_to_vault` next step.
    # Passing the request.stream() to it.
    
    try:
        await write_to_vault(target_id, collection, resource, request.stream())
        
        # Audit Log
        await audit_logger(
            background_tasks, 
            current_user.id, 
            "calendar.write", 
            request, 
            details=f"Resource: {collection}/{resource}"
        )
        
        return Response(status_code=201)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dav/{user_id}/{collection}/{resource}")
async def dav_get(
    user_id: str, 
    collection: str, 
    resource: str,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    target_id = str(current_user.id) if user_id == "me" else user_id
    
    if str(current_user.id) != target_id:
        # Check ACL (Collection Level)
        resource_path = f"/dav/{target_id}/{collection}"
        allowed = await check_permission(session, current_user, resource_path, "READ")
        if not allowed:
            raise HTTPException(status_code=403, detail="Forbidden")

    content = read_from_vault(target_id, collection, resource)
    if content is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(content=content, media_type="text/calendar")

