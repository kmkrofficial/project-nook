from fastapi import APIRouter, Header, Depends, Response, Request, HTTPException, status
from fastapi.responses import RedirectResponse
from typing import Optional
from app.utils.xml_builder import current_user_principal
from app.api import deps
from app.models.user import User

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
    
    # Access Control Check: current_user.id must match target_id (for now)
    if str(current_user.id) != target_id:
        raise HTTPException(status_code=403, detail="Access Forbidden")

    content = current_user_principal(target_id)
    return Response(content=content, media_type="application/xml", status_code=207)

from app.services.storage import write_to_vault, read_from_vault, ensure_dirs, _get_safe_path

@router.put("/dav/{user_id}/{collection}/{resource}")
async def dav_put(
    user_id: str, 
    collection: str, 
    resource: str, 
    request: Request,
    current_user: User = Depends(deps.get_current_user)
):
    target_id = str(current_user.id) if user_id == "me" else user_id
    if str(current_user.id) != target_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    body = await request.body()
    try:
        content = body.decode("utf-8")
        await write_to_vault(target_id, collection, resource, content)
        return Response(status_code=201)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/dav/{user_id}/{collection}/{resource}")
async def dav_get(
    user_id: str, 
    collection: str, 
    resource: str,
    current_user: User = Depends(deps.get_current_user)
):
    target_id = str(current_user.id) if user_id == "me" else user_id
    if str(current_user.id) != target_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    content = read_from_vault(target_id, collection, resource)
    if content is None:
        raise HTTPException(status_code=404, detail="Not Found")
    return Response(content=content, media_type="text/calendar")

