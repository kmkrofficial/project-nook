from fastapi import APIRouter, Depends, Query
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path
from app.utils.calendar_helper import parse_ics_to_dict
from app.utils.contact_helper import parse_vcard_to_dict
from pydantic import BaseModel
from typing import List, Optional, Literal
import json

router = APIRouter()


class SearchResult(BaseModel):
    type: Literal["event", "contact", "task", "journal"]
    id: str
    title: str
    snippet: str


class SearchResponse(BaseModel):
    query: str
    results: List[SearchResult]
    total: int


def _make_snippet(text: str, query: str, context_chars: int = 80) -> str:
    """Extract a snippet around the first match."""
    idx = text.lower().find(query.lower())
    if idx == -1:
        return text[:100]
    start = max(0, idx - context_chars // 2)
    end = min(len(text), idx + len(query) + context_chars // 2)
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet = snippet + "..."
    return snippet


@router.get("/search", response_model=SearchResponse)
async def search(
    q: str = Query(..., min_length=1, max_length=200),
    type: Optional[str] = Query(None, description="Filter by type: event, contact, task, journal"),
    current_user: User = Depends(deps.get_current_user),
):
    """Search across all content types for the current user."""
    results: List[SearchResult] = []
    query_lower = q.lower()
    user_id = str(current_user.id)
    base = get_base_path()

    # Search events
    if not type or type == "event":
        cal_dir = base / user_id / "calendar"
        if cal_dir.exists():
            for f in cal_dir.glob("*.ics"):
                try:
                    content = f.read_text(encoding="utf-8")
                    data = parse_ics_to_dict(content)
                    searchable = " ".join(
                        filter(None, [data.get("summary", ""), data.get("description", ""), data.get("location", "")])
                    )
                    if query_lower in searchable.lower():
                        results.append(
                            SearchResult(
                                type="event",
                                id=data.get("uid", f.stem),
                                title=data.get("summary", "Untitled"),
                                snippet=_make_snippet(searchable, query_lower),
                            )
                        )
                except Exception:
                    continue

    # Search contacts
    if not type or type == "contact":
        contacts_dir = base / user_id / "contacts"
        if contacts_dir.exists():
            for f in contacts_dir.glob("*.vcf"):
                try:
                    content = f.read_text(encoding="utf-8")
                    data = parse_vcard_to_dict(content)
                    searchable = " ".join(
                        filter(
                            None,
                            [
                                data.get("name", ""),
                                data.get("email", ""),
                                data.get("phone", ""),
                                data.get("organization", ""),
                                data.get("notes", ""),
                            ],
                        )
                    )
                    if query_lower in searchable.lower():
                        results.append(
                            SearchResult(
                                type="contact",
                                id=data.get("uid", f.stem),
                                title=data.get("name", "Unknown"),
                                snippet=_make_snippet(searchable, query_lower),
                            )
                        )
                except Exception:
                    continue

    # Search tasks
    if not type or type == "task":
        tasks_file = base / user_id / "tasks.json"
        if tasks_file.exists():
            try:
                tasks = json.loads(tasks_file.read_text(encoding="utf-8"))
                for task in tasks:
                    if query_lower in task.get("text", "").lower():
                        results.append(
                            SearchResult(
                                type="task",
                                id=task["id"],
                                title=task["text"],
                                snippet=task["text"][:100],
                            )
                        )
            except Exception:
                pass

    # Search journal
    if not type or type == "journal":
        journal_dir = base / user_id / "journal"
        if journal_dir.exists():
            for f in journal_dir.glob("*.md"):
                try:
                    content = f.read_text(encoding="utf-8")
                    if query_lower in content.lower():
                        results.append(
                            SearchResult(
                                type="journal",
                                id=f.stem,
                                title=f"Journal: {f.stem}",
                                snippet=_make_snippet(content, query_lower),
                            )
                        )
                except Exception:
                    continue

    return SearchResponse(query=q, results=results, total=len(results))
