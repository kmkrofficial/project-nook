import pytest
from httpx import AsyncClient
from app.core.security import create_access_token, get_password_hash
from app.models.user import User, Role

@pytest.fixture
async def admin_token(session):
    admin = User(email="admin@test.com", hashed_password=get_password_hash("pw"), is_active=True, is_superuser=True)
    session.add(admin)
    await session.commit()
    await session.refresh(admin)
    return create_access_token(subject="admin@test.com"), admin.id

@pytest.fixture
async def user_token(session):
    user = User(email="user@test.com", hashed_password=get_password_hash("pw"), is_active=True, is_superuser=False)
    session.add(user)
    await session.commit()
    return create_access_token(subject="user@test.com")

@pytest.mark.asyncio
async def test_admin_crud_access(client: AsyncClient, admin_token):
    token, _ = admin_token
    headers = {"Authorization": f"Bearer {token}"}
    
    # List Users
    response = await client.get("/api/v1/users", headers=headers)
    assert response.status_code == 200
    assert len(response.json()) >= 1
    
    # Create User
    new_user = {"email": "new@test.com", "password": "newpassword"}
    response = await client.post("/api/v1/users", json=new_user, headers=headers)
    assert response.status_code == 200
    new_id = response.json()["id"]
    
    # Update User
    update_data = {"email": "updated@test.com"}
    response = await client.patch(f"/api/v1/users/{new_id}", json=update_data, headers=headers)
    assert response.status_code == 200
    assert response.json()["email"] == "updated@test.com"
    
    # Delete User (Standard)
    response = await client.delete(f"/api/v1/users/{new_id}", headers=headers)
    assert response.status_code == 200

@pytest.mark.asyncio
async def test_forbidden_access(client: AsyncClient, user_token):
    headers = {"Authorization": f"Bearer {user_token}"}
    
    # Try List
    response = await client.get("/api/v1/users", headers=headers)
    assert response.status_code == 403
    
    # Try Create
    response = await client.post("/api/v1/users", json={"email": "hacker@test.com"}, headers=headers)
    assert response.status_code == 403

@pytest.mark.asyncio
async def test_last_survivor_guard(client: AsyncClient, session):
    # Create only ONE admin
    admin = User(email="last@admin.com", hashed_password=get_password_hash("pw"), is_active=True, is_superuser=True)
    session.add(admin)
    await session.commit()
    await session.refresh(admin)
    
    token = create_access_token(subject="last@admin.com")
    headers = {"Authorization": f"Bearer {token}"}
    
    # Try to delete self (the only admin)
    response = await client.delete(f"/api/v1/users/{admin.id}", headers=headers)
    assert response.status_code == 400
    assert "last Super Admin" in response.json()["detail"]
    
    # Create Second Admin
    admin2 = User(email="second@admin.com", hashed_password=get_password_hash("pw"), is_active=True, is_superuser=True)
    session.add(admin2)
    await session.commit()
    
    # Now try delete again
    response = await client.delete(f"/api/v1/users/{admin.id}", headers=headers)
    assert response.status_code == 200
