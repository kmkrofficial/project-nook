import io
import os
import zipfile
import shutil
import tempfile
from pathlib import Path
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlmodel import Session
from app.core.db import get_session
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path
from app.core.config import settings

router = APIRouter()


@router.get("/system/backup")
async def create_backup(
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """Create a ZIP backup of the vault and database. Superuser only."""
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Only superusers can create backups")

    vault_path = get_base_path()

    # Parse DB path from DATABASE_URL
    db_url = settings.DATABASE_URL
    # sqlite+aiosqlite:///./nook.db -> ./nook.db
    db_path_str = db_url.split("///")[-1] if "///" in db_url else None

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        # Add vault files
        if vault_path.exists():
            for file_path in vault_path.rglob("*"):
                if file_path.is_file() and not file_path.name.endswith(".lock"):
                    arcname = f"vault/{file_path.relative_to(vault_path)}"
                    zf.write(file_path, arcname)

        # Add database file
        if db_path_str:
            db_path = Path(db_path_str).resolve()
            if db_path.exists():
                zf.write(db_path, "nook.db")

    buf.seek(0)
    timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    filename = f"nook_backup_{timestamp}.zip"

    return StreamingResponse(
        buf,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/system/restore")
async def restore_backup(
    file: UploadFile = File(...),
    current_user: User = Depends(deps.get_current_user),
    session: Session = Depends(get_session),
):
    """Restore from a ZIP backup. Superuser only. This replaces vault data."""
    if not current_user.is_superuser:
        raise HTTPException(status_code=403, detail="Only superusers can restore backups")

    if not file.filename or not file.filename.endswith(".zip"):
        raise HTTPException(status_code=400, detail="File must be a .zip archive")

    vault_path = get_base_path()
    content = await file.read()

    # Validate ZIP
    try:
        zf = zipfile.ZipFile(io.BytesIO(content))
    except zipfile.BadZipFile:
        raise HTTPException(status_code=400, detail="Invalid ZIP file")

    # Security: check for path traversal in zip entries
    for name in zf.namelist():
        resolved = (vault_path / name).resolve()
        # Allow vault/ prefixed files and nook.db at root
        if not (name.startswith("vault/") or name == "nook.db"):
            raise HTTPException(
                status_code=400,
                detail=f"Unexpected file in backup: {name}",
            )
        if name.startswith("vault/"):
            # Verify resolved path is inside vault
            if not str(resolved).startswith(str(vault_path.resolve())):
                raise HTTPException(status_code=400, detail="Path traversal detected in ZIP")

    # Extract vault files
    with tempfile.TemporaryDirectory() as tmpdir:
        zf.extractall(tmpdir)

        # Restore vault
        extracted_vault = Path(tmpdir) / "vault"
        if extracted_vault.exists():
            # Clear existing vault and replace
            if vault_path.exists():
                shutil.rmtree(vault_path)
            shutil.copytree(extracted_vault, vault_path)

        # Restore database
        extracted_db = Path(tmpdir) / "nook.db"
        if extracted_db.exists():
            db_url = settings.DATABASE_URL
            db_path_str = db_url.split("///")[-1] if "///" in db_url else None
            if db_path_str:
                db_path = Path(db_path_str).resolve()
                shutil.copy2(extracted_db, db_path)

    zf.close()

    return {"message": "Backup restored successfully. Restart the server to apply database changes."}
