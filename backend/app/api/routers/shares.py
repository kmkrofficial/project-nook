from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from app.core.db import get_session
from app.api import deps
from app.models.user import User
from app.models.auth import Share
from pydantic import BaseModel
from typing import List, Optional, Literal

router = APIRouter()


class ShareCreate(BaseModel):
    shared_with_email: str
    resource_path: str  # e.g. "calendar", "contacts"
    permission_level: Literal["READ", "WRITE", "ADMIN"] = "READ"


class ShareResponse(BaseModel):
    id: int
    resource_owner_id: int
    shared_with_user_id: int
    shared_with_email: Optional[str] = None
    resource_path: str
    permission_level: str


@router.get("/shares", response_model=List[ShareResponse])
async def list_shares(
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """List all shares owned by the current user."""
    statement = select(Share).where(Share.resource_owner_id == current_user.id)
    results = await session.exec(statement)
    shares = results.all()

    # Enrich with email
    enriched = []
    for share in shares:
        target_user = await session.get(User, share.shared_with_user_id)
        enriched.append(
            ShareResponse(
                id=share.id,
                resource_owner_id=share.resource_owner_id,
                shared_with_user_id=share.shared_with_user_id,
                shared_with_email=target_user.email if target_user else None,
                resource_path=share.resource_path,
                permission_level=share.permission_level,
            )
        )
    return enriched


@router.get("/shares/shared-with-me", response_model=List[ShareResponse])
async def list_shared_with_me(
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """List all resources shared with the current user."""
    statement = select(Share).where(Share.shared_with_user_id == current_user.id)
    results = await session.exec(statement)
    shares = results.all()

    enriched = []
    for share in shares:
        owner = await session.get(User, share.resource_owner_id)
        enriched.append(
            ShareResponse(
                id=share.id,
                resource_owner_id=share.resource_owner_id,
                shared_with_user_id=share.shared_with_user_id,
                shared_with_email=owner.email if owner else None,
                resource_path=share.resource_path,
                permission_level=share.permission_level,
            )
        )
    return enriched


@router.post("/shares", response_model=ShareResponse)
async def create_share(
    share_in: ShareCreate,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """Share a resource with another user."""
    # Find target user
    result = await session.exec(select(User).where(User.email == share_in.shared_with_email))
    target_user = result.first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found")

    if target_user.id == current_user.id:
        raise HTTPException(status_code=400, detail="Cannot share with yourself")

    # Check for duplicate
    existing = await session.exec(
        select(Share).where(
            Share.resource_owner_id == current_user.id,
            Share.shared_with_user_id == target_user.id,
            Share.resource_path == share_in.resource_path,
        )
    )
    if existing.first():
        raise HTTPException(status_code=400, detail="Share already exists for this user and resource")

    share = Share(
        resource_owner_id=current_user.id,
        shared_with_user_id=target_user.id,
        resource_path=share_in.resource_path,
        permission_level=share_in.permission_level,
    )
    session.add(share)
    await session.commit()
    await session.refresh(share)

    return ShareResponse(
        id=share.id,
        resource_owner_id=share.resource_owner_id,
        shared_with_user_id=share.shared_with_user_id,
        shared_with_email=target_user.email,
        resource_path=share.resource_path,
        permission_level=share.permission_level,
    )


@router.put("/shares/{share_id}", response_model=ShareResponse)
async def update_share(
    share_id: int,
    permission_level: Literal["READ", "WRITE", "ADMIN"],
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """Update the permission level of a share."""
    share = await session.get(Share, share_id)
    if not share or share.resource_owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Share not found")

    share.permission_level = permission_level
    session.add(share)
    await session.commit()
    await session.refresh(share)

    target_user = await session.get(User, share.shared_with_user_id)
    return ShareResponse(
        id=share.id,
        resource_owner_id=share.resource_owner_id,
        shared_with_user_id=share.shared_with_user_id,
        shared_with_email=target_user.email if target_user else None,
        resource_path=share.resource_path,
        permission_level=share.permission_level,
    )


@router.delete("/shares/{share_id}")
async def delete_share(
    share_id: int,
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """Revoke a share."""
    share = await session.get(Share, share_id)
    if not share or share.resource_owner_id != current_user.id:
        raise HTTPException(status_code=404, detail="Share not found")

    await session.delete(share)
    await session.commit()
    return {"message": "Share revoked"}
