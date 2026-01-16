from pydantic import BaseModel, EmailStr, Field
from uuid import UUID, uuid4
from datetime import datetime
from typing import Optional

# This is the one the error is complaining about!
class UserCreate(BaseModel):
    email: EmailStr
    password: str

class UserDB(BaseModel):
    id: UUID = Field(default_factory=uuid4)
    email: EmailStr
    hashed_password: str
    created_at: datetime = Field(default_factory=datetime.utcnow)

# We will need these for the Books part later
class BookBase(BaseModel):
    title: str
    author: str
    genre: Optional[str] = None

class BookDB(BookBase):
    id: UUID = Field(default_factory=uuid4)
    user_id: str  # Storing as string for easier MongoDB lookups
    created_at: datetime = Field(default_factory=datetime.utcnow)