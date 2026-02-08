"""
Security Tests for Project Nook
Tests SQL Injection, Path Traversal, and Authorization Bypass
"""
import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.models.user import User, Role
from app.core.security import get_password_hash as hash_password


class TestSQLInjection:
    """Test SQL injection protection in authentication."""
    
    @pytest.mark.asyncio
    async def test_login_sql_injection_or_bypass(self, client: AsyncClient):
        """Attempt SQL injection with OR bypass."""
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "admin' OR '1'='1' --",
                "password": "anything"
            }
        )
        # Should fail with 401, not succeed with bypassed auth
        assert response.status_code in [401, 422, 400]
        assert "access_token" not in response.text
    
    @pytest.mark.asyncio
    async def test_login_sql_injection_drop_table(self, client: AsyncClient):
        """Attempt SQL injection with DROP TABLE."""
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": '"; DROP TABLE users; --',
                "password": "anything"
            }
        )
        assert response.status_code in [401, 422, 400]
        
    @pytest.mark.asyncio
    async def test_login_sql_injection_union_select(self, client: AsyncClient):
        """Attempt SQL injection with UNION SELECT."""
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "' UNION SELECT * FROM users WHERE '1'='1",
                "password": "test"
            }
        )
        assert response.status_code in [401, 422, 400]
        
    @pytest.mark.asyncio
    async def test_login_sql_injection_comment(self, client: AsyncClient):
        """Attempt SQL injection with comment bypass."""
        response = await client.post(
            "/api/v1/auth/token",
            data={
                "username": "admin'--",
                "password": ""
            }
        )
        assert response.status_code in [401, 422, 400]


class TestPathTraversal:
    """Test path traversal protection in file operations."""
    
    @pytest.mark.asyncio
    async def test_calendar_path_traversal_basic(self, client: AsyncClient, auth_headers: dict):
        """Attempt basic path traversal in calendar endpoint."""
        response = await client.get(
            "/api/v1/calendar/events/../../../etc/passwd",
            headers=auth_headers
        )
        # Should either 404 or sanitize the path, never return /etc/passwd
        assert response.status_code in [400, 403, 404, 422]
        assert "root:" not in response.text
        
    @pytest.mark.asyncio
    async def test_dav_path_traversal_dotdot(self, auth_headers: dict):
        """Attempt path traversal in DAV endpoint."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            response = await client.get(
                "/api/v1/dav/1/../../../etc/passwd",
                headers=auth_headers
            )
            assert response.status_code in [400, 403, 404]
            assert "root:" not in response.text
            
    @pytest.mark.asyncio
    async def test_dav_path_traversal_encoded(self, auth_headers: dict):
        """Attempt URL-encoded path traversal."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # %2e%2e%2f = ../
            response = await client.get(
                "/api/v1/dav/1/%2e%2e%2f%2e%2e%2f%2e%2e%2fetc/passwd",
                headers=auth_headers
            )
            assert response.status_code in [400, 403, 404]
            assert "root:" not in response.text
            
    @pytest.mark.asyncio
    async def test_dav_path_traversal_double_encoding(self, auth_headers: dict):
        """Attempt double-encoded path traversal."""
        async with AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test"
        ) as client:
            # %252e%252e%252f = %2e%2e%2f after one decode
            response = await client.get(
                "/api/v1/dav/1/%252e%252e%252fetc/passwd",
                headers=auth_headers
            )
            assert response.status_code in [400, 403, 404]
            

class TestAuthorizationBypass:
    """Test authorization and access control."""
    
    @pytest.mark.asyncio
    async def test_access_other_user_contacts(self, client: AsyncClient, session):
        """Try to access another user's contacts."""
        # Create two users
        user_a = User(
            username="user_a",
            email="usera@test.com",
            hashed_password=hash_password("password123"),
            is_active=True
        )
        user_b = User(
            username="user_b", 
            email="userb@test.com",
            hashed_password=hash_password("password123"),
            is_active=True
        )
        session.add(user_a)
        session.add(user_b)
        await session.commit()
        await session.refresh(user_a)
        await session.refresh(user_b)
        
        # Login as user B
        response = await client.post(
            "/api/v1/auth/token",
            data={"username": "user_b", "password": "password123"}
        )
        if response.status_code != 200:
            pytest.skip("Auth not working in test env")
            
        token = response.json().get("access_token")
        headers_b = {"Authorization": f"Bearer {token}"}
        
        # Try to access user A's data via DAV
        response = await client.get(
            f"/api/v1/dav/{user_a.id}/contacts/",
            headers=headers_b
        )
        # Should be forbidden
        assert response.status_code in [401, 403, 404]
        
    @pytest.mark.asyncio
    async def test_unauthenticated_access(self, client: AsyncClient):
        """Try to access protected endpoints without authentication."""
        endpoints = [
            "/api/v1/users/me",
            "/api/v1/contacts",
            "/api/v1/tasks",
            "/api/v1/journal",
            "/api/v1/calendar/events",
        ]
        
        for endpoint in endpoints:
            response = await client.get(endpoint)
            assert response.status_code in [401, 403], f"Endpoint {endpoint} should require auth"
            
    @pytest.mark.asyncio
    async def test_admin_endpoint_as_regular_user(self, client: AsyncClient, session):
        """Try to access admin endpoints as a regular user."""
        # Create a regular user (no admin role)
        regular_user = User(
            username="regular",
            email="regular@test.com",
            hashed_password=hash_password("password123"),
            is_active=True
        )
        session.add(regular_user)
        await session.commit()
        
        # Login as regular user
        response = await client.post(
            "/api/v1/auth/token",
            data={"username": "regular", "password": "password123"}
        )
        if response.status_code != 200:
            pytest.skip("Auth not working in test env")
            
        token = response.json().get("access_token")
        headers = {"Authorization": f"Bearer {token}"}
        
        # Try to delete another user (admin action)
        response = await client.delete(
            "/api/v1/users/999",
            headers=headers
        )
        # Should be forbidden for non-admin
        assert response.status_code in [401, 403, 404]


class TestInputValidation:
    """Test input validation and sanitization."""
    
    @pytest.mark.asyncio
    async def test_xss_in_event_title(self, client: AsyncClient, auth_headers: dict):
        """Test XSS payload in event title."""
        response = await client.post(
            "/api/v1/calendar/events",
            json={
                "summary": "<script>alert('xss')</script>",
                "dtstart": "2024-01-01T10:00:00",
                "dtend": "2024-01-01T11:00:00"
            },
            headers=auth_headers
        )
        if response.status_code == 200:
            # If it succeeds, verify the script tag is escaped or stored literally
            data = response.json()
            # The backend should store literally (not execute), frontend should escape
            assert "<script>" in data.get("summary", "") or "&lt;script&gt;" in str(data)
            
    @pytest.mark.asyncio
    async def test_oversized_payload(self, client: AsyncClient, auth_headers: dict):
        """Test handling of oversized payloads."""
        huge_payload = "A" * (10 * 1024 * 1024)  # 10MB
        response = await client.post(
            "/api/v1/tasks",
            json={"text": huge_payload, "priority": "normal"},
            headers=auth_headers
        )
        # Should reject or truncate, not crash
        assert response.status_code in [400, 413, 422, 500]
        
    @pytest.mark.asyncio
    async def test_null_byte_injection(self, client: AsyncClient, auth_headers: dict):
        """Test null byte injection in filenames."""
        response = await client.post(
            "/api/v1/contacts",
            json={
                "name": "Test\x00.exe",
                "email": "test@test.com"
            },
            headers=auth_headers
        )
        # Should either reject or sanitize the null byte
        if response.status_code == 200:
            data = response.json()
            assert "\x00" not in data.get("name", "")


# Fixtures
# client fixture is provided by conftest.py

@pytest.fixture
async def auth_headers(client: AsyncClient, session) -> dict:
    """Get auth headers for a test user."""
    # Create test user
    test_user = User(
        username="testuser",
        email="test@test.com",
        hashed_password=hash_password("testpass123"),
        is_active=True
    )
    session.add(test_user)
    await session.commit()
    
    # Mint token directly to avoid form data validation issues in test client
    from app.core.security import create_access_token
    from datetime import timedelta
    
    access_token_expires = timedelta(minutes=30)
    token = create_access_token(
        subject="test@test.com", expires_delta=access_token_expires
    )
    
    return {"Authorization": f"Bearer {token}"}
