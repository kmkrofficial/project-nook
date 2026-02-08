import pytest
from sqlmodel import Session, SQLModel
import pytest_asyncio
from sqlalchemy.pool import StaticPool
from app.services.acl import check_permission
from app.models.user import User, Role
from app.models.auth import Share
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel.ext.asyncio.session import AsyncSession
from sqlalchemy.orm import sessionmaker

@pytest_asyncio.fixture
async def session_acl():
    engine = create_async_engine(
        "sqlite+aiosqlite://", 
        connect_args={"check_same_thread": False}, 
        poolclass=StaticPool
    )
    async with engine.begin() as conn:
        await conn.run_sync(SQLModel.metadata.create_all)
        
    async_session = sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )
    async with async_session() as session:
        yield session

@pytest.mark.asyncio
async def test_acl_owner_access(session_acl):
    user = User(id=1, email="owner@test.com", hashed_password="pw", is_active=True)
    # No need to add to DB effectively for check_permission pure logic unless it queries properties?
    # check_permission accesses user.id and queries Share table.
    
    resource = "/dav/1/calendar"
    
    # 1. Ownership check (Implicit)
    assert await check_permission(session_acl, user, resource, "READ")
    assert await check_permission(session_acl, user, resource, "WRITE")

@pytest.mark.asyncio
async def test_acl_admin_access(session_acl):
    role = Role(name="admin")
    session_acl.add(role)
    await session_acl.commit()
    await session_acl.refresh(role)
    
    user = User(id=2, email="admin@test.com", hashed_password="pw", role_id=role.id, role=role)
    
    resource = "/dav/99/calendar"
    
    # 2. Admin Check
    assert await check_permission(session_acl, user, resource, "WRITE")

@pytest.mark.asyncio
async def test_acl_share_access(session_acl):
    user1 = User(id=1, email="u1@TEST.com", hashed_password="pw")
    user2 = User(id=2, email="u2@test.com", hashed_password="pw")
    session_acl.add(user1)
    session_acl.add(user2)
    await session_acl.commit()
    
    resource = "calendar/work"
    
    # Share: U1 shares with U2 [READ]
    share = Share(resource_owner_id=user1.id, shared_with_user_id=user2.id, 
                  resource_path=resource, permission_level="READ")
    session_acl.add(share)
    await session_acl.commit()
    
    # U2 tries to read
    assert await check_permission(session_acl, user2, resource, "READ") == True
    
    # U2 tries to write (Should Fail)
    assert await check_permission(session_acl, user2, resource, "WRITE") == False
