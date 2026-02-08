from fastapi import APIRouter, Depends, HTTPException
from app.api import deps
from app.models.user import User
from app.services.storage import get_base_path
from pydantic import BaseModel
from typing import List, Optional, Literal
from datetime import datetime
import json
import uuid

router = APIRouter()

class TaskBase(BaseModel):
    text: str
    priority: Literal["low", "normal", "high"] = "normal"

class TaskCreate(TaskBase):
    pass

class TaskUpdate(BaseModel):
    text: Optional[str] = None
    completed: Optional[bool] = None
    priority: Optional[Literal["low", "normal", "high"]] = None

class TaskResponse(TaskBase):
    id: str
    completed: bool
    created_at: str

def _get_tasks_file(user_id: str):
    """Get path to user's tasks.json file."""
    return get_base_path() / str(user_id) / "tasks.json"

def _read_tasks(user_id: str) -> List[dict]:
    """Read all tasks for a user."""
    tasks_file = _get_tasks_file(user_id)
    if not tasks_file.exists():
        return []
    try:
        return json.loads(tasks_file.read_text(encoding="utf-8"))
    except:
        return []

def _write_tasks(user_id: str, tasks: List[dict]):
    """Write tasks to user's file."""
    tasks_file = _get_tasks_file(user_id)
    tasks_file.parent.mkdir(parents=True, exist_ok=True)
    tasks_file.write_text(json.dumps(tasks, indent=2), encoding="utf-8")

@router.get("/tasks", response_model=List[TaskResponse])
async def list_tasks(
    current_user: User = Depends(deps.get_current_user)
):
    """List all tasks for the current user."""
    tasks = _read_tasks(str(current_user.id))
    return tasks

@router.post("/tasks", response_model=TaskResponse)
async def create_task(
    task_in: TaskCreate,
    current_user: User = Depends(deps.get_current_user)
):
    """Create a new task."""
    tasks = _read_tasks(str(current_user.id))
    
    new_task = {
        "id": str(uuid.uuid4()),
        "text": task_in.text,
        "priority": task_in.priority,
        "completed": False,
        "created_at": datetime.utcnow().isoformat() + "Z"
    }
    
    tasks.insert(0, new_task)  # Add to top
    _write_tasks(str(current_user.id), tasks)
    
    return new_task

@router.put("/tasks/{task_id}", response_model=TaskResponse)
async def update_task(
    task_id: str,
    task_in: TaskUpdate,
    current_user: User = Depends(deps.get_current_user)
):
    """Update a task."""
    tasks = _read_tasks(str(current_user.id))
    
    for task in tasks:
        if task["id"] == task_id:
            if task_in.text is not None:
                task["text"] = task_in.text
            if task_in.completed is not None:
                task["completed"] = task_in.completed
            if task_in.priority is not None:
                task["priority"] = task_in.priority
            
            _write_tasks(str(current_user.id), tasks)
            return task
    
    raise HTTPException(status_code=404, detail="Task not found")

@router.delete("/tasks/{task_id}")
async def delete_task(
    task_id: str,
    current_user: User = Depends(deps.get_current_user)
):
    """Delete a task."""
    tasks = _read_tasks(str(current_user.id))
    
    original_len = len(tasks)
    tasks = [t for t in tasks if t["id"] != task_id]
    
    if len(tasks) == original_len:
        raise HTTPException(status_code=404, detail="Task not found")
    
    _write_tasks(str(current_user.id), tasks)
    return {"message": "Task deleted"}
