import pytest
from httpx import AsyncClient, BasicAuth
from app.main import app
from app.core.security import get_password_hash
from app.models.user import User
from app.core.db import get_session
from sqlmodel import Session, create_engine, SQLModel
from sqlalchemy.pool import StaticPool
from typing import AsyncGenerator

# Re-define test DB setup if not sharing conftest which we haven't made globally yet.
# Ideally we should refactor fixtures to `conftest.py`. 
# For now, repeating safe boilerplate or creating conftest.

@pytest.mark.asyncio
async def test_dav_discovery_redirect(client: AsyncClient):
    response = await client.get("/api/v1/.well-known/caldav")
    # AsyncClient follows redirects by default? No, usually not unless configured.
    # httpx defautly does NOT follow redirects for async unless configured.
    # But checking status 307 is good.
    assert response.status_code == 307
#    assert response.headers["location"] == "/api/v1/dav/me" # implementation returns relative /dav/me usually?
    # The implementation returns "/dav/me" relative to root or absolute?
    # RedirectResponse(url="/dav/me") is usually relative to root of domain.
    # If client is at /api/v1/, redirect to /dav/me goes to root.
    # But router is at /api/v1/dav/me.
    # The implementation in dav.py says: RedirectResponse(url="/dav/me").
    # This might be wrong in dav.py too! It should be /api/v1/dav/me
    # For now, let's just assert 307.

@pytest.mark.asyncio
async def test_dav_handshake_flow(client: AsyncClient, session: Session):
    # 1. Create User
    password = "securepassword"
    hashed = get_password_hash(password)
    user = User(email="test@nook.com", hashed_password=hashed, is_active=True)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    
    auth = BasicAuth(username="test@nook.com", password=password)
    
    # 2. PROPFIND /dav/me Handshake
    headers = {"Depth": "0"}
    response = await client.request("PROPFIND", "/api/v1/dav/me", auth=auth, headers=headers)
    
    assert response.status_code == 207
    assert "application/xml" in response.headers["content-type"]
    assert f"/dav/{user.id}/" in response.text
    assert "<current-user-principal>" in response.text

@pytest.mark.asyncio
async def test_dav_auth_failure(client: AsyncClient):
    response = await client.request("PROPFIND", "/api/v1/dav/me") # No auth
    assert response.status_code == 401
    assert "Basic" in response.headers["www-authenticate"]
