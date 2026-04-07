from typing import Optional, List, Dict, Any
from sqlmodel import SQLModel, Field, Relationship
from sqlalchemy import Column, JSON
from typing import Optional, List, Dict, Any

class UserSettings(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", unique=True)
    theme: str = Field(default="deep-black")
    language: str = Field(default="en")
    timezone: str = Field(default="UTC")
    
    user: "User" = Relationship(back_populates="settings")

class Role(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
    permissions: Dict[str, Any] = Field(default={}, sa_column=Column(JSON))
    
    users: List["User"] = Relationship(back_populates="role")

class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = Field(default=True)
    is_superuser: bool = Field(default=False)
    role_id: Optional[int] = Field(default=None, foreign_key="role.id")
    
    role: Optional[Role] = Relationship(back_populates="users")
    settings: Optional[UserSettings] = Relationship(back_populates="user", sa_relationship_kwargs={"uselist": False})
    sessions: list["UserSession"] = Relationship(back_populates="user")

class UserUpdate(SQLModel):
    email: Optional[str] = None
    password: Optional[str] = None
    # Settings fields can be flat here or nested. Flat is easier for simple forms.
    theme: Optional[str] = None
    language: Optional[str] = None
    
class UserRead(SQLModel):
    id: int
    email: str
    is_active: bool
    is_superuser: bool
    settings: Optional[UserSettings] = None
