"""Tests for the search endpoint."""
import pytest
from pathlib import Path
from app.services.storage import get_base_path


@pytest.fixture
def setup_vault(tmp_path, monkeypatch):
    """Create a temporary vault with test data."""
    vault = tmp_path / "vault"
    vault.mkdir()

    # Patch get_base_path
    monkeypatch.setattr("app.services.storage.get_base_path", lambda: vault)
    monkeypatch.setattr("app.api.routers.search.get_base_path", lambda: vault)

    # User 1 data
    user_dir = vault / "1"

    # Calendar event
    cal_dir = user_dir / "calendar"
    cal_dir.mkdir(parents=True)
    (cal_dir / "test-uid.ics").write_text(
        "BEGIN:VCALENDAR\r\nBEGIN:VEVENT\r\nUID:test-uid\r\n"
        "SUMMARY:Team Standup Meeting\r\nDTSTART:20260401T090000\r\n"
        "DTEND:20260401T093000\r\nDESCRIPTION:Daily standup\r\n"
        "END:VEVENT\r\nEND:VCALENDAR",
        encoding="utf-8",
    )

    # Contact
    contacts_dir = user_dir / "contacts"
    contacts_dir.mkdir(parents=True)
    (contacts_dir / "contact-uid.vcf").write_text(
        "BEGIN:VCARD\r\nVERSION:3.0\r\nUID:contact-uid\r\n"
        "FN:Alice Johnson\r\nEMAIL;TYPE=INTERNET:alice@example.com\r\n"
        "TEL;TYPE=CELL:555-1234\r\nORG:Acme Corp\r\n"
        "END:VCARD",
        encoding="utf-8",
    )

    # Tasks
    import json
    (user_dir / "tasks.json").write_text(
        json.dumps([
            {"id": "task-1", "text": "Review pull request", "priority": "high", "completed": False, "created_at": "2026-04-01T10:00:00Z"},
            {"id": "task-2", "text": "Buy groceries", "priority": "low", "completed": False, "created_at": "2026-04-01T11:00:00Z"},
        ]),
        encoding="utf-8",
    )

    # Journal
    journal_dir = user_dir / "journal"
    journal_dir.mkdir(parents=True)
    (journal_dir / "2026-04-01.md").write_text(
        "# April First\n\nToday I worked on the search feature for Project Nook.",
        encoding="utf-8",
    )

    return vault


@pytest.mark.asyncio
async def test_search_events(client, session, setup_vault):
    """Search should find calendar events by summary."""
    # First create a user so auth works
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/search?q=standup", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(r["type"] == "event" for r in data["results"])
    assert any("Standup" in r["title"] for r in data["results"])


@pytest.mark.asyncio
async def test_search_contacts(client, session, setup_vault):
    """Search should find contacts by name."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/search?q=alice", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(r["type"] == "contact" for r in data["results"])


@pytest.mark.asyncio
async def test_search_tasks(client, session, setup_vault):
    """Search should find tasks by text."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/search?q=pull+request", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(r["type"] == "task" for r in data["results"])


@pytest.mark.asyncio
async def test_search_journal(client, session, setup_vault):
    """Search should find journal entries by content."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/search?q=search+feature", headers=headers)
    assert response.status_code == 200
    data = response.json()
    assert data["total"] >= 1
    assert any(r["type"] == "journal" for r in data["results"])


@pytest.mark.asyncio
async def test_search_with_type_filter(client, session, setup_vault):
    """Search should respect the type filter."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Search for something that appears in events but filter by task
    response = await client.get("/api/v1/search?q=standup&type=task", headers=headers)
    assert response.status_code == 200
    data = response.json()
    # Standup only exists in events, so tasks should return 0
    assert all(r["type"] == "task" for r in data["results"])


@pytest.mark.asyncio
async def test_search_empty_query_rejected(client, session):
    """Search with empty query should be rejected."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(id=1, email="test@test.com", hashed_password=get_password_hash("password"), is_active=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="test@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/search?q=", headers=headers)
    assert response.status_code == 422  # Validation error
