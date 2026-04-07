from typing import Optional
from sqlmodel import SQLModel, Field, Relationship
from datetime import datetime

class UserSession(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id")
    token_signature: str = Field(index=True) # Hash of the access token or JTI
    ip_address: Optional[str] = None
    user_agent: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_active_at: datetime = Field(default_factory=datetime.utcnow)
    
    user: "User" = Relationship(back_populates="sessions")
