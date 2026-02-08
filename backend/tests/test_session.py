import pytest
from httpx import AsyncClient
from app.core.security import create_access_token, decode_token
from app.core.config import settings
from datetime import timedelta, datetime
import time

@pytest.mark.asyncio
async def test_session_valid_jwt(client: AsyncClient, session):
    """Test standard valid JWT access."""
    # Create user is done in conftest/setup usually, but we can do ad-hoc
    # Or just mint a token for a known user if tests run in sequence
    # For isolation, let's assume we have a user from previous tests or creating one is cheap/safe
    # Since we are using an empty in-memory DB each session (conftest), we need a user.
    from app.models.user import User
    from app.core.security import get_password_hash
    
    user = User(email="session@test.com", hashed_password=get_password_hash("pw"), is_active=True)
    session.add(user)
    await session.commit()
    
    token = create_access_token(subject="session@test.com")
    
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert response.json()["email"] == "session@test.com"
    # No sliding header yet
    assert "x-new-token" not in response.headers

@pytest.mark.asyncio
async def test_session_expired_jwt(client: AsyncClient):
    """Test expired JWT."""
    # Mint expired token
    token = create_access_token(subject="session@test.com", expires_delta=timedelta(minutes=-1))
    
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401

@pytest.mark.asyncio
async def test_session_sliding_window(client: AsyncClient, session):
    """Test token refresh when close to expiry."""
    # Setup User
    from app.models.user import User
    from app.core.security import get_password_hash
    user = User(email="session@test.com", hashed_password=get_password_hash("pw"), is_active=True)
    session.add(user)
    await session.commit()

    # Mint token expiring in 30 mins (threshold is < 60 mins)
    token = create_access_token(subject="session@test.com", expires_delta=timedelta(minutes=30))
    
    response = await client.get("/api/v1/users/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    
    # Check for refresh header
    assert "x-new-token" in response.headers
    new_token = response.headers["x-new-token"]
    
    # Verify new token is valid and has longer expiry
    payload = decode_token(new_token)
    assert payload["sub"] == "session@test.com"
    
    # Compare expiration: New token should be ~12 hours from now
    # Old token was ~30 mins from now.
    exp = payload["exp"]
    now = datetime.utcnow().timestamp()
    # 12 hours = 43200 seconds
    assert exp - now > 40000 

@pytest.mark.asyncio
async def test_hybrid_auth_basic_fallback(client: AsyncClient, session):
    """Test Basic Auth still works as fallback."""
    # Setup User
    from app.models.user import User
    from app.core.security import get_password_hash
    user = User(email="session@test.com", hashed_password=get_password_hash("pw"), is_active=True)
    session.add(user)
    await session.commit()

    # Token not provided
    auth = ("session@test.com", "pw")
    response = await client.get("/api/v1/users/me", auth=auth)
    assert response.status_code == 200
    assert response.json()["email"] == "session@test.com"

@pytest.mark.asyncio
async def test_session_cookie_rotation(client: AsyncClient, session):
    """Test cookie authentication and rotation."""
    # Setup User
    from app.models.user import User
    from app.core.security import get_password_hash
    user = User(email="cookie@test.com", hashed_password=get_password_hash("pw"), is_active=True)
    session.add(user)
    await session.commit()

    # Mint token close to expiry
    token = create_access_token(subject="cookie@test.com", expires_delta=timedelta(minutes=30))
    
    # Use Cookie
    client.cookies = {"access_token": token}
    
    response = await client.get("/api/v1/users/me")
    assert response.status_code == 200
    
    # Verify Set-Cookie header present
    assert "access_token" in response.cookies
    new_token = response.cookies["access_token"]
    assert new_token != token
    
    # Verify new token validity
    payload = decode_token(new_token)
    assert payload["sub"] == "cookie@test.com"
