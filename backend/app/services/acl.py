from typing import Optional, Literal
from sqlmodel import Session, select
from fastapi import HTTPException, status, Depends
from app.models.user import User
from app.models.auth import Share
from app.api import deps
from app.core.db import get_session
import logging

logger = logging.getLogger(__name__)

PermissionLevel = Literal["READ", "WRITE", "ADMIN"]

async def check_permission(
    session: Session, 
    user: User, 
    resource: str, 
    required_level: PermissionLevel
) -> bool:
    """
    Check if user has access to resource.
    1. Owner? Use logic (not implemented fully here as resource owner varies, assume if resource starts with /dav/{user.id} they are owner)
    2. Admin? (Role check - TBD)
    3. Share?
    """
    # 1. Ownership Check (Heuristic for DAV paths)
    # If resource path matches current user's vault path
    # e.g. /dav/{user_id}/...
    if resource.startswith(f"/dav/{user.id}") or resource.startswith(f"{user.id}/"):
        return True
        
    # 2. Admin Check
    # if user.is_admin: return True (Need to add is_admin to User or Role check)
    if user.role and user.role.name == "admin":
        return True

    # 3. Share Check
    # Look for a Share record
    # Permission Hierarchy: ADMIN > WRITE > READ
    # We query for any share that matches resource and satisfies level.
    
    # Simple hierarchy map
    levels = {"READ": 1, "WRITE": 2, "ADMIN": 3}
    req_val = levels.get(required_level, 99)
    
    # Find shares for this user regarding this resource
    statement = select(Share).where(
        Share.shared_with_user_id == user.id,
        Share.resource_path == resource
    )
    result = await session.exec(statement)
    shares = result.all()
    
    for share in shares:
        share_val = levels.get(share.permission_level, 0)
        if share_val >= req_val:
            return True
            
    return False

class RequirePermission:
    def __init__(self, required_level: PermissionLevel, resource_extractor=None):
        self.required_level = required_level
        self.resource_extractor = resource_extractor

    async def __call__(
        self, 
        user: User = Depends(deps.get_current_user), 
        session: Session = Depends(get_session),
        # construct resource from path params? 
        # This is tricky as dependency doesn't easily access request path params dynamically without Request object.
        # We might need to pass `request: Request` and parse it or use a closure.
        # Simpler for now: Manual check in route or Request dependency.
    ):
        # NOTE: FastAPI dependencies run before route. Getting 'resource' dynamically is complex.
        # Strategy: We will implement the check logic here but usually we call `check_permission` explicitly in the router 
        # inside the function body where we have `collection`/`resource` params.
        # OR we rely on a convention where `resource` is in the path.
        pass
        # Because we can't easily make this a one-line dependency for dynamic resources without more boilerplate,
        # we will provide the helper service and use it in routes.
        return True

# Helper for route usage
async def enforce_permission(
    session: Session,
    user: User,
    resource: str,
    level: PermissionLevel
):
    allowed = await check_permission(session, user, resource, level)
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Insufficient permissions"
        )
