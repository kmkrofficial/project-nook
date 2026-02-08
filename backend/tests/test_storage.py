import pytest
import asyncio
import os
from pathlib import Path
from app.services.storage import write_to_vault, read_from_vault, get_base_path

# We use the existing 'backend' directory structure for tests by default, 
# but we want to ensure we don't pollute real data. 

@pytest.fixture
def test_vault(tmp_path, monkeypatch):
    # Override the vault path to a temp dir
    new_vault = tmp_path / "data" / "vault"
    new_vault.mkdir(parents=True)
    
    # Patch the get_base_path function to return our temp path
    monkeypatch.setattr("app.services.storage.get_base_path", lambda: new_vault)
    return new_vault

@pytest.mark.asyncio
async def test_atomic_write_read(test_vault):
    user_id = "user1"
    collection = "calendar"
    filename = "event.ics"
    content = "BEGIN:VCALENDAR\nVERSION:2.0\nEND:VCALENDAR"
    
    await write_to_vault(user_id, collection, filename, content)
    
    read_content = read_from_vault(user_id, collection, filename)
    assert read_content == content
    
    # Verify file exists on disk
    assert (test_vault / user_id / collection / filename).exists()

@pytest.mark.asyncio
async def test_path_traversal_prevention(test_vault):
    user_id = "user1"
    collection = "calendar"
    
    # Attempt to write outside vault
    filename = "../../../secret.txt"
    content = "hacked"
    
    with pytest.raises(PermissionError, match="Path Traversal"):
        await write_to_vault(user_id, collection, filename, content)

@pytest.mark.asyncio
async def test_file_locking_mechanism(test_vault):
    # This is hard to robustly test without multiprocessing/threads because flslock is per-process usually?
    # Actually fcntl/flock behavior implies file description locks. 
    # If we are in the same process, it depends on how we open the file (dup fd vs new open).
    # Since checking for real concurrency is complex in unit tests, 
    # we verify that the Lock mechanism creates the lock file and doesn't crash.
    
    user_id = "user1"
    collection = "locking"
    filename = "test.txt"
    content = "A"
    
    # First write
    await write_to_vault(user_id, collection, filename, content)
    
    # Verify lock file was made (implementation detail)
    lock_file = test_vault / user_id / collection / (filename + ".lock")
    assert lock_file.exists()
    
    # Second write overwrites
    new_content = "B"
    await write_to_vault(user_id, collection, filename, new_content)
    assert read_from_vault(user_id, collection, filename) == new_content

