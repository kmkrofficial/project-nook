import pytest
import shutil
from pathlib import Path
from httpx import AsyncClient
from app.main import app
from app.models.user import User, Role
from app.models.auth import Share
from app.core.config import settings
from app.core.security import get_password_hash

# Helper to clear vault during tests
VAULT_TEST = Path("./vault_test")

@pytest.fixture(autouse=True)
def setup_teardown_vault():
    if VAULT_TEST.exists():
        shutil.rmtree(VAULT_TEST)
    VAULT_TEST.mkdir(exist_ok=True)
    
    # Save original storage path
    original = settings.NOOK_STORAGE_PATH
    settings.NOOK_STORAGE_PATH = str(VAULT_TEST)
    
    yield
    
    # settings.NOOK_STORAGE_PATH = original # Config is singleton, might need better reset
    if VAULT_TEST.exists():
        shutil.rmtree(VAULT_TEST)

@pytest.mark.asyncio
async def test_golden_path_story(client: AsyncClient, session):
    # Story: Admin creates User -> User logs in -> User writes file -> User shares file -> Guest reads file
    
    # 1. Admin setup (fixture or manual)
    # We'll just create the admin user directly in DB for speed
    admin_role = Role(name="admin", permissions={"admin": True})
    session.add(admin_role)
    await session.commit()
    await session.refresh(admin_role)
    
    admin = User(email="admin@nook.local", hashed_password="pw", is_active=True, role_id=admin_role.id)
    session.add(admin)
    await session.commit()
    
    # 2. Login as Admin
    # For now, we mock the auth dependency or use OIDC mock. 
    # But since we have Basic Auth middleware active for DAV, let's use that for DAV interaction
    # For API interaction (User creation), we use JWT. 
    # Let's assume we use the DB directly for user creation step to simulate "Admin Dashboard" action.
    
    user_a = User(email="alice@nook.local", hashed_password=get_password_hash("pw"), is_active=True)
    user_b = User(email="bob@nook.local", hashed_password=get_password_hash("pw"), is_active=True)
    session.add(user_a)
    session.add(user_b)
    await session.commit()
    
    # 3. User A (Alice) PUTs a calendar event
    # Using Basic Auth
    auth_alice = ("alice@nook.local", "pw")
    
    ics_content = "BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\nSUMMARY:Alice Event\nEND:VEVENT\nEND:VCALENDAR"
    
    response = await client.put(
        f"/api/v1/dav/{user_a.id}/calendar/event.ics",
        content=ics_content,
        auth=auth_alice
    )
    assert response.status_code in [201, 204]
    
    # Verify file exists
    assert (VAULT_TEST / str(user_a.id) / "calendar" / "event.ics").exists()
    
    # 4. Share with Bob
    # We call the ACL/Share logic directly or via API if we had a Share endpoint.
    # We didn't explicitly build a "Share API Endpoint" in the instructions, but we built the ACL engine.
    # So we'll insert a Share record manually to simulate the "Admin/User sharing UI" action.
    share = Share(
        resource_owner_id=user_a.id,
        shared_with_user_id=user_b.id,
        resource_path=f"/dav/{user_a.id}/calendar",
        permission_level="READ"
    )
    session.add(share)
    await session.commit()
    
    # 5. Bob uses App Token to access Alice's calendar
    from app.models.auth import AppToken
    
    # Simulate App Token generation
    raw_token = "nook_secret_token_123"
    bob_token = AppToken(
        user_id=user_b.id,
        description="Bob's iPhone",
        hashed_token=get_password_hash(raw_token)
    )
    session.add(bob_token)
    await session.commit()
    
    # Authenticate using App Token
    auth_bob = ("bob@nook.local", raw_token)
    
    # GET /dav/{alice_id}/calendar/event.ics
    response = await client.get(
        f"/api/v1/dav/{user_a.id}/calendar/event.ics",
        auth=auth_bob
    )
    
    assert response.status_code == 200
    assert "Alice Event" in response.text
    
    # 6. Bob attempts to WRITE (Should Fail)
    response = await client.put(
        f"/api/v1/dav/{user_a.id}/calendar/hacker.ics",
        content="hack",
        auth=auth_bob
    )
    assert response.status_code in [403, 401] # Depends on how check_permission raises
