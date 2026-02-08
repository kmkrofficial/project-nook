from datetime import datetime
from typing import Optional
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, String, Integer, DateTime

class AuditLog(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: Optional[int] = Field(default=None, foreign_key="user.id", index=True)
    action: str = Field(index=True)
    ip_address: Optional[str] = Field(default=None)
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    details: Optional[str] = Field(default=None)

class Share(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    resource_owner_id: int = Field(foreign_key="user.id", index=True)
    shared_with_user_id: int = Field(foreign_key="user.id", index=True)
    resource_path: str = Field(index=True) # e.g. "calendar", "calendar/work"
    permission_level: str = Field(default="READ") # READ, WRITE, ADMIN

class AppToken(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    description: str = Field(default="Dav Client")
    hashed_token: str
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_used_at: Optional[datetime] = Field(default=None)
