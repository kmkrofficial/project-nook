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

@pytest.fixture(name="session_fixture")
def session_fixture():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    SQLModel.metadata.create_all(engine)
    with Session(engine) as session:
        yield session
    SQLModel.metadata.drop_all(engine)

@pytest.fixture(name="client")
async def client_fixture(session_fixture):
    # Dependency override
    def get_session_override():
        yield session_fixture
        
    app.dependency_overrides[get_session] = get_session_override
    
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
    
    app.dependency_overrides.clear()

@pytest.mark.asyncio
async def test_dav_discovery_redirect(client: AsyncClient):
    response = await client.get("/.well-known/caldav")
    # AsyncClient follows redirects by default? No, usually not unless configured.
    # httpx defautly does NOT follow redirects for async unless configured.
    # But checking status 307 is good.
    assert response.status_code == 307
    assert response.headers["location"] == "/dav/me"

@pytest.mark.asyncio
async def test_dav_handshake_flow(client: AsyncClient, session_fixture: Session):
    # 1. Create User
    password = "securepassword"
    hashed = get_password_hash(password)
    user = User(email="test@nook.com", hashed_password=hashed, is_active=True)
    session_fixture.add(user)
    session_fixture.commit()
    session_fixture.refresh(user)
    
    auth = BasicAuth(username="test@nook.com", password=password)
    
    # 2. PROPFIND /dav/me Handshake
    headers = {"Depth": "0"}
    response = await client.request("PROPFIND", "/dav/me", auth=auth, headers=headers)
    
    assert response.status_code == 207
    assert "application/xml" in response.headers["content-type"]
    assert f"/dav/{user.id}/" in response.text
    assert "<current-user-principal>" in response.text

@pytest.mark.asyncio
async def test_dav_auth_failure(client: AsyncClient):
    response = await client.request("PROPFIND", "/dav/me") # No auth
    assert response.status_code == 401
    assert "Basic" in response.headers["www-authenticate"]
