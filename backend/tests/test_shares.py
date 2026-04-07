"""Tests for the shares endpoints."""
import pytest


@pytest.mark.asyncio
async def test_create_and_list_shares(client, session):
    """Create a share and verify it appears in the list."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    # Create two users
    user1 = User(email="owner@test.com", hashed_password=get_password_hash("password"), is_active=True)
    user2 = User(email="friend@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user1)
    session.add(user2)
    await session.commit()
    await session.refresh(user1)
    await session.refresh(user2)

    token = create_access_token(subject="owner@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create a share
    response = await client.post(
        "/api/v1/shares",
        json={
            "shared_with_email": "friend@test.com",
            "resource_path": "calendar",
            "permission_level": "READ",
        },
        headers=headers,
    )
    assert response.status_code == 200
    share = response.json()
    assert share["shared_with_email"] == "friend@test.com"
    assert share["resource_path"] == "calendar"
    assert share["permission_level"] == "READ"

    # List shares
    response = await client.get("/api/v1/shares", headers=headers)
    assert response.status_code == 200
    shares = response.json()
    assert len(shares) == 1
    assert shares[0]["shared_with_email"] == "friend@test.com"


@pytest.mark.asyncio
async def test_shared_with_me(client, session):
    """Verify shared-with-me endpoint."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token
    from app.models.auth import Share

    user1 = User(email="owner@test.com", hashed_password=get_password_hash("password"), is_active=True)
    user2 = User(email="friend@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user1)
    session.add(user2)
    await session.commit()
    await session.refresh(user1)
    await session.refresh(user2)

    # Create share directly in DB
    share = Share(
        resource_owner_id=user1.id,
        shared_with_user_id=user2.id,
        resource_path="calendar",
        permission_level="WRITE",
    )
    session.add(share)
    await session.commit()

    # Check from friend's perspective
    token = create_access_token(subject="friend@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/shares/shared-with-me", headers=headers)
    assert response.status_code == 200
    shares = response.json()
    assert len(shares) == 1
    assert shares[0]["permission_level"] == "WRITE"


@pytest.mark.asyncio
async def test_cannot_share_with_self(client, session):
    """Sharing with yourself should fail."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="me@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="me@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        "/api/v1/shares",
        json={
            "shared_with_email": "me@test.com",
            "resource_path": "calendar",
            "permission_level": "READ",
        },
        headers=headers,
    )
    assert response.status_code == 400
    assert "yourself" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_delete_share(client, session):
    """Revoking a share should remove it."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user1 = User(email="owner@test.com", hashed_password=get_password_hash("password"), is_active=True)
    user2 = User(email="friend@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user1)
    session.add(user2)
    await session.commit()
    await session.refresh(user1)

    token = create_access_token(subject="owner@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create
    resp = await client.post(
        "/api/v1/shares",
        json={
            "shared_with_email": "friend@test.com",
            "resource_path": "calendar",
            "permission_level": "READ",
        },
        headers=headers,
    )
    share_id = resp.json()["id"]

    # Delete
    resp = await client.delete(f"/api/v1/shares/{share_id}", headers=headers)
    assert resp.status_code == 200

    # Verify gone
    resp = await client.get("/api/v1/shares", headers=headers)
    assert len(resp.json()) == 0


@pytest.mark.asyncio
async def test_duplicate_share_rejected(client, session):
    """Creating a duplicate share should fail."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user1 = User(email="owner@test.com", hashed_password=get_password_hash("password"), is_active=True)
    user2 = User(email="friend@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user1)
    session.add(user2)
    await session.commit()

    token = create_access_token(subject="owner@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    payload = {
        "shared_with_email": "friend@test.com",
        "resource_path": "calendar",
        "permission_level": "READ",
    }

    # First creates fine
    resp = await client.post("/api/v1/shares", json=payload, headers=headers)
    assert resp.status_code == 200

    # Duplicate fails
    resp = await client.post("/api/v1/shares", json=payload, headers=headers)
    assert resp.status_code == 400
    assert "already exists" in resp.json()["detail"].lower()
