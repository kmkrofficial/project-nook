from fastapi import APIRouter, Header, Depends, Response, Request, HTTPException, status, BackgroundTasks
from app.middleware.audit import audit_logger
from fastapi.responses import RedirectResponse
from typing import Optional
from app.utils.xml_builder import current_user_principal, collection_propfind_response, calendar_multiget_response, calendar_query_response
from app.api import deps
from app.models.user import User
from app.services.acl import check_permission
from app.core.db import get_session
from sqlmodel import Session
import xml.etree.ElementTree as ET

router = APIRouter()

@router.get("/.well-known/caldav")
async def discovery_caldav():
    return RedirectResponse(url="/dav/me", status_code=307)

@router.get("/.well-known/carddav")
async def discovery_carddav():
    return RedirectResponse(url="/dav/me", status_code=307)

@router.api_route("/dav/{user_id}", methods=["OPTIONS"])
@router.api_route("/dav/{user_id}/{collection}", methods=["OPTIONS"])
async def dav_options(
    user_id: str, 
    request: Request,
    collection: Optional[str] = None,
    current_user: User = Depends(deps.get_current_user)
):
    resp = Response(status_code=200)
    resp.headers["DAV"] = "1, 2, 3, calendar-access, addressbook"
    resp.headers["Allow"] = "OPTIONS, PROPFIND, REPORT, HEAD, GET, PUT, DELETE, MKCOL, MKCALENDAR"
    return resp

@router.api_route("/dav/{user_id}", methods=["PROPFIND"])
async def dav_propfind(
    user_id: str, 
    request: Request,
    current_user: User = Depends(deps.get_current_user)
):
    target_id = str(current_user.id) if user_id == "me" else user_id
    return Response(content=current_user_principal(target_id), media_type="application/xml", status_code=207)

@router.api_route("/dav/{user_id}/{collection}", methods=["PROPFIND", "MKCALENDAR", "MKCOL", "REPORT", "POST"])
async def dav_collection_handler(
    user_id: str,
    collection: str,
    request: Request,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    """Unified collection handler for PROPFIND, MKCALENDAR, MKCOL, and REPORT."""
    method = request.method.upper()
    target_id = str(current_user.id) if user_id == "me" else user_id

    # --- PROPFIND ---
    if method == "PROPFIND":
        if str(current_user.id) != target_id:
            resource_path = f"/dav/{target_id}/{collection}"
            allowed = await check_permission(session, current_user, resource_path, "READ")
            if not allowed:
                raise HTTPException(status_code=403, detail="Forbidden")

        from app.services.storage import get_base_path
        col_path = get_base_path() / target_id / collection
        resources = []
        if col_path.exists():
            for f in col_path.iterdir():
                if f.is_file() and not f.name.endswith(".lock"):
                    resources.append(f.name)

        content = collection_propfind_response(target_id, collection, resources)
        return Response(content=content, media_type="application/xml", status_code=207)

    # --- MKCALENDAR / MKCOL ---
    if method in ("MKCALENDAR", "MKCOL"):
        if str(current_user.id) != target_id:
            raise HTTPException(status_code=403, detail="Forbidden")

        from app.services.storage import get_base_path
        col_path = get_base_path() / target_id / collection
        if col_path.exists():
            raise HTTPException(status_code=405, detail="Collection already exists")
        col_path.mkdir(parents=True, exist_ok=True)
        return Response(status_code=201)

    # --- REPORT ---
    if method in ("REPORT", "POST"):
        if str(current_user.id) != target_id:
            resource_path = f"/dav/{target_id}/{collection}"
            allowed = await check_permission(session, current_user, resource_path, "READ")
            if not allowed:
                raise HTTPException(status_code=403, detail="Forbidden")

        body = await request.body()
        xml_body = body.decode("utf-8") if body else ""

        from app.services.storage import get_base_path, read_from_vault

        hrefs = []
        is_multiget = False
        try:
            root = ET.fromstring(xml_body)
            tag = root.tag.split("}")[-1] if "}" in root.tag else root.tag
            if tag == "calendar-multiget":
                is_multiget = True
                for href_elem in root.iter():
                    htag = href_elem.tag.split("}")[-1] if "}" in href_elem.tag else href_elem.tag
                    if htag == "href" and href_elem.text:
                        parts = href_elem.text.rstrip("/").split("/")
                        if parts and parts[-1].endswith((".ics", ".vcf")):
                            hrefs.append(parts[-1])
        except ET.ParseError:
            pass

        col_path = get_base_path() / target_id / collection
        resources = {}

        if is_multiget and hrefs:
            for href in hrefs:
                content = read_from_vault(target_id, collection, href)
                if content:
                    resources[href] = content
        else:
            if col_path.exists():
                for f in col_path.iterdir():
                    if f.is_file() and not f.name.endswith(".lock"):
                        resources[f.name] = f.read_text(encoding="utf-8")

        content = calendar_multiget_response(target_id, collection, resources)
        return Response(content=content, media_type="application/xml", status_code=207)

    raise HTTPException(status_code=405, detail="Method Not Allowed")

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

    try:
        await write_to_vault(target_id, collection, resource, request.stream())
        
        await audit_logger(
            background_tasks, 
            current_user.id, 
            "dav.write", 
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
        resource_path = f"/dav/{target_id}/{collection}"
        allowed = await check_permission(session, current_user, resource_path, "READ")
        if not allowed:
            raise HTTPException(status_code=403, detail="Forbidden")

    content = read_from_vault(target_id, collection, resource)
    if content is None:
        raise HTTPException(status_code=404, detail="Not Found")
    
    media = "text/calendar" if resource.endswith(".ics") else "text/vcard" if resource.endswith(".vcf") else "application/octet-stream"
    return Response(content=content, media_type=media)

@router.delete("/dav/{user_id}/{collection}/{resource}")
async def dav_delete(
    user_id: str,
    collection: str,
    resource: str,
    request: Request,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session)
):
    """DELETE a resource from a collection."""
    target_id = str(current_user.id) if user_id == "me" else user_id
    
    if str(current_user.id) != target_id:
        resource_path = f"/dav/{target_id}/{collection}"
        allowed = await check_permission(session, current_user, resource_path, "WRITE")
        if not allowed:
            raise HTTPException(status_code=403, detail="Forbidden")

    from app.services.storage import delete_from_vault
    deleted = delete_from_vault(target_id, collection, resource)
    if not deleted:
        raise HTTPException(status_code=404, detail="Not Found")
    
    await audit_logger(background_tasks, current_user.id, "dav.delete", request, details=f"Resource: {collection}/{resource}")
    return Response(status_code=204)

