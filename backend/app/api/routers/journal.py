from fastapi import APIRouter, Depends, HTTPException
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime, date
import re

router = APIRouter()

class JournalEntryPreview(BaseModel):
    date: str  # YYYY-MM-DD
    preview: str  # First ~100 chars

class JournalEntry(BaseModel):
    date: str
    content: str

class JournalUpdate(BaseModel):
    content: str

def _get_journal_dir(user_id: str):
    """Get path to user's journal directory."""
    return get_base_path() / str(user_id) / "journal"

def _get_entry_path(user_id: str, entry_date: str):
    """Get path to a specific journal entry."""
    # Validate date format
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", entry_date):
        raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    return _get_journal_dir(user_id) / f"{entry_date}.md"

@router.get("/journal", response_model=List[JournalEntryPreview])
async def list_entries(
    current_user: User = Depends(deps.get_current_user)
):
    """List all journal entries for the current user."""
    journal_dir = _get_journal_dir(str(current_user.id))
    
    if not journal_dir.exists():
        return []
    
    entries = []
    for f in sorted(journal_dir.glob("*.md"), reverse=True):
        try:
            date_str = f.stem  # filename without extension
            content = f.read_text(encoding="utf-8")
            # Get first line or first 100 chars as preview
            preview = content.split("\n")[0][:100] if content else ""
            entries.append(JournalEntryPreview(date=date_str, preview=preview))
        except:
            continue
    
    return entries

@router.get("/journal/{entry_date}", response_model=JournalEntry)
async def get_entry(
    entry_date: str,
    current_user: User = Depends(deps.get_current_user)
):
    """Get a specific journal entry by date."""
    entry_path = _get_entry_path(str(current_user.id), entry_date)
    
    if not entry_path.exists():
        # Return empty entry for new dates
        return JournalEntry(date=entry_date, content="")
    
    content = entry_path.read_text(encoding="utf-8")
    return JournalEntry(date=entry_date, content=content)

@router.put("/journal/{entry_date}", response_model=JournalEntry)
async def update_entry(
    entry_date: str,
    entry_in: JournalUpdate,
    current_user: User = Depends(deps.get_current_user)
):
    """Create or update a journal entry."""
    entry_path = _get_entry_path(str(current_user.id), entry_date)
    
    # Create directory if needed
    entry_path.parent.mkdir(parents=True, exist_ok=True)
    
    # Write content
    entry_path.write_text(entry_in.content, encoding="utf-8")
    
    return JournalEntry(date=entry_date, content=entry_in.content)

@router.delete("/journal/{entry_date}")
async def delete_entry(
    entry_date: str,
    current_user: User = Depends(deps.get_current_user)
):
    """Delete a journal entry."""
    entry_path = _get_entry_path(str(current_user.id), entry_date)
    
    if not entry_path.exists():
        raise HTTPException(status_code=404, detail="Entry not found")
    
    entry_path.unlink()
    return {"message": "Entry deleted"}
