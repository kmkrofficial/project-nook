import pytest
from httpx import AsyncClient
from sqlmodel import Session, select
from app.models.user import User
from app.models.auth import AppToken
from app.core.security import get_password_hash, verify_password

@pytest.mark.asyncio
async def test_app_token_lifecycle(client: AsyncClient, session: Session):
    # 1. Setup User
    user = User(email="token_user@nook.local", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()
    await session.refresh(user)

    # 2. Login to get JWT (simulating Admin UI usage)
    # Actually, we can just use the API directly with a dependency override or by mocking, 
    # but let's use the actual login flow to be safe or just inject the dependency?
    # For speed, let's assume we are authenticated via dependency override in conftest OR just mint a token.
    from app.core.security import create_access_token
    access_token = create_access_token(subject=user.email)
    headers = {"Authorization": f"Bearer {access_token}"}

    # 3. Create App Token
    response = await client.post(
        "/api/v1/tokens",
        headers=headers,
        json={"description": "Test Device"}
    )
    assert response.status_code == 200
    data = response.json()
    assert "token" in data
    raw_token = data["token"]
    token_id = data["id"]
    assert raw_token.startswith("nook_")

    # 4. Verify Token in DB
    db_token = await session.get(AppToken, token_id)
    assert db_token is not None
    assert verify_password(raw_token, db_token.hashed_token)

    # 5. Authenticate using App Token (Basic Auth) against a protected endpoint
    # We use a DAV endpoint or similar that supports Basic Auth fallback.
    # /api/v1/users/me supports it (as per deps.py refactor).
    auth_response = await client.get(
        "/api/v1/users/me",
        auth=(user.email, raw_token)
    )
    assert auth_response.status_code == 200
    assert auth_response.json()["email"] == user.email

    # 6. Verify last_used_at updated (need to refresh from DB)
    await session.refresh(db_token)
    assert db_token.last_used_at is not None

    # 7. Revoke Token
    del_response = await client.delete(f"/api/v1/tokens/{token_id}", headers=headers)
    assert del_response.status_code == 200

    # 8. Authenticate again (Should Fail)
    fail_response = await client.get(
        "/api/v1/users/me",
        auth=(user.email, raw_token)
    )
    assert fail_response.status_code == 401
