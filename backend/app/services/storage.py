import os
import sys
import tempfile
import asyncio
from pathlib import Path
from typing import Union, Optional
import logging

# Configure Logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Platform Specific Locking ---
if sys.platform == "win32":
    import msvcrt
    
    class FileLock:
        def __init__(self, file_obj):
            self.fd = file_obj.fileno()

        def acquire(self):
            # LK_NBLCK: Non-blocking lock. Raises OSError if fails.
            # Lock 1 byte
            try:
                msvcrt.locking(self.fd, msvcrt.LK_NBLCK, 1)
            except OSError:
                raise BlockingIOError("File is locked")

        def release(self):
            msvcrt.locking(self.fd, msvcrt.LK_UNLCK, 1)

else:
    import fcntl

    class FileLock:
        def __init__(self, file_obj):
            self.fd = file_obj.fileno()

        def acquire(self):
            # LOCK_EX: Exclusive Lock
            # LOCK_NB: Non-blocking (raise error if locked)
            try:
                fcntl.flock(self.fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise BlockingIOError("File is locked")

        def release(self):
            fcntl.flock(self.fd, fcntl.LOCK_UN)

# --- Storage Service ---

from app.core.config import settings

def get_base_path() -> Path:
    return Path(settings.NOOK_STORAGE_PATH).resolve()

def _get_safe_path(user_id: str, collection: str, filename: str) -> Path:
    """
    Sanitize and resolve the path to prevent traversal attacks.
    Dir structure: data/vault/{user_id}/{collection}/{filename}
    """
    base = get_base_path()
    target_dir = base / str(user_id) / collection
    target_file = target_dir / filename
    
    # Resolve absolute paths
    try:
        resolved_target = target_file.resolve()
        resolved_base = base.resolve()
    except OSError:
        # If file doesn't exist yet, resolve parent
        # But we must ensure the parent chain is safe
        resolved_target = Path(os.path.abspath(target_file))
        resolved_base = Path(os.path.abspath(base))

    # Basic jail check
    if not str(resolved_target).startswith(str(resolved_base)):
        raise PermissionError(f"Path Traversal Detected: {filename}")
        
    return target_file

def ensure_dirs(path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)

from typing import Union, Optional, AsyncIterator, Any
async def write_to_vault(user_id: str, collection: str, filename: str, content: Union[str, bytes, AsyncIterator[bytes]]):
    """
    Atomic write:
    1. Lock target file (if exists) - actually for atomic replacement we lock the directory or use optimistic replacement.
       However, to prevent concurrent *writes* logic overlap, we can use a lock file.
       For this implementation, since we rely on atomic rename, the critical section is the rename.
       But if strict locking is requested to prevent data race (User A overwrites User B's pending change), 
       we should lock a separate '.lock' file or the file itself. 
       
       Simpler approach for v1: Atomic Rename is sufficient for integrity. 
       To prevent 'lost updates', clients usually use ETag (If-Match).
       
       The user request asked for 'File Locking mechanism... to prevent two requests from writing... simultaneously'.
       So we will lock the target path (create if needed) during the operation.
    """
    target_path = _get_safe_path(user_id, collection, filename)
    ensure_dirs(target_path)
    
    # Create a lock file to coordinate specific resource access
    lock_path = target_path.with_suffix(target_path.suffix + ".lock")
    
    # 1. Acquire Lock
    # We open (or create) a lockfile to synchronize access
    lock_file = open(lock_path, "wb") if lock_path.exists() else open(lock_path, "wb+")
    
    flock = FileLock(lock_file)
    try:
        flock.acquire()
        
        # 2. Write to Temp File
        # dir=target_path.parent ensures rename is on same filesystem (atomic)
        # Using binary mode for universal support (streams often bytes)
        with tempfile.NamedTemporaryFile("wb", dir=target_path.parent, delete=False) as tmp:
            if hasattr(content, "__aiter__"):
                # Async Stream
                async for chunk in content:
                    tmp.write(chunk if isinstance(chunk, bytes) else chunk.encode("utf-8"))
            elif isinstance(content, str):
                tmp.write(content.encode("utf-8"))
            else:
                tmp.write(content) # Assume bytes
                
            tmp.flush()
            os.fsync(tmp.fileno()) # Ensure write to disk
            tmp_name = tmp.name
            
        # 3. Atomic Rename
        os.replace(tmp_name, target_path)
        logger.info(f"Successfully wrote {target_path}")
        
    except BlockingIOError:
        logger.warning(f"Concurrent write blocked for {filename}")
        raise BlockingIOError("Resource is currently locked by another process")
    except Exception as e:
        logger.error(f"Write error: {e}")
        if 'tmp_name' in locals() and os.path.exists(tmp_name):
            os.remove(tmp_name)
        raise e
    finally:
        flock.release()
        lock_file.close()
        # Clean up lock file? Generally harmless to leave, but cleaner to remove if we can guarantee no race there.
        # For simplicity, we keep it or ignore it.

def read_from_vault(user_id: str, collection: str, filename: str) -> Optional[str]:
    target_path = _get_safe_path(user_id, collection, filename)
    
    if not target_path.exists():
        return None
        
    # Read implies shared lock usually, but for simple MVP we just read.
    # If a write happens during read, OS usually handles it (new inode vs old inode).
    # Since we use atomic rename, we will either read old file or new file, never partial.
    return target_path.read_text(encoding="utf-8")

def delete_from_vault(user_id: str, collection: str, filename: str) -> bool:
    target_path = _get_safe_path(user_id, collection, filename)
    if target_path.exists():
        os.remove(target_path)
        logger.info(f"Deleted {target_path}")
        return True
    return False
