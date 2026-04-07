"""Tests for backup and restore endpoints."""
import pytest
import zipfile
import io


@pytest.mark.asyncio
async def test_backup_requires_superuser(client, session):
    """Non-superusers should not be able to create backups."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="user@test.com", hashed_password=get_password_hash("password"), is_active=True, is_superuser=False)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="user@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/system/backup", headers=headers)
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_backup_creates_zip(client, session, tmp_path, monkeypatch):
    """Superusers should get a valid ZIP backup."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="admin@test.com", hashed_password=get_password_hash("password"), is_active=True, is_superuser=True)
    session.add(user)
    await session.commit()

    # Setup a small vault
    vault = tmp_path / "vault"
    vault.mkdir()
    user_dir = vault / "1" / "calendar"
    user_dir.mkdir(parents=True)
    (user_dir / "event.ics").write_text("BEGIN:VCALENDAR\r\nEND:VCALENDAR", encoding="utf-8")

    monkeypatch.setattr("app.api.routers.backup.get_base_path", lambda: vault)

    token = create_access_token(subject="admin@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.get("/api/v1/system/backup", headers=headers)
    assert response.status_code == 200
    assert "application/zip" in response.headers.get("content-type", "")

    # Validate it's a valid ZIP
    zf = zipfile.ZipFile(io.BytesIO(response.content))
    names = zf.namelist()
    assert any("vault/" in n for n in names)


@pytest.mark.asyncio
async def test_restore_requires_superuser(client, session):
    """Non-superusers should not be able to restore backups."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="user@test.com", hashed_password=get_password_hash("password"), is_active=True, is_superuser=False)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="user@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create a dummy zip
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("vault/1/test.txt", "test")
    buf.seek(0)

    response = await client.post(
        "/api/v1/system/restore",
        files={"file": ("backup.zip", buf, "application/zip")},
        headers=headers,
    )
    assert response.status_code == 403


@pytest.mark.asyncio
async def test_restore_rejects_invalid_zip(client, session):
    """Restore should reject non-ZIP files."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="admin@test.com", hashed_password=get_password_hash("password"), is_active=True, is_superuser=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="admin@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    response = await client.post(
        "/api/v1/system/restore",
        files={"file": ("backup.zip", io.BytesIO(b"not a zip"), "application/zip")},
        headers=headers,
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_restore_rejects_path_traversal(client, session):
    """Restore should reject ZIP files with path traversal entries."""
    from app.models.user import User
    from app.core.security import get_password_hash, create_access_token

    user = User(email="admin@test.com", hashed_password=get_password_hash("password"), is_active=True, is_superuser=True)
    session.add(user)
    await session.commit()

    token = create_access_token(subject="admin@test.com")
    headers = {"Authorization": f"Bearer {token}"}

    # Create a zip with a suspicious entry
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("../../../etc/passwd", "hacked")
    buf.seek(0)

    response = await client.post(
        "/api/v1/system/restore",
        files={"file": ("backup.zip", buf, "application/zip")},
        headers=headers,
    )
    assert response.status_code == 400
