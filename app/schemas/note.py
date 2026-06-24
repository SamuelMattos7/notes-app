from pydantic import BaseModel, ConfigDict, Field, EmailStr 
from datetime import datetime
from app.schemas.user import UserPublic
from app.schemas.tag import TagResponsePrivate
from app.schemas.note_file import NoteFileResponse

class NoteBase(BaseModel):
    title: str = Field(min_length=4, max_length=96)
    content: str = Field(min_length=0)
    is_pinned: bool = Field(default=False)

class NoteCreate(NoteBase):
    tags: list[str]    
    
class NoteUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=4, max_length=96)
    content: str | None = Field(default=None, min_length=1)
    is_pinned: bool | None = None
    tags: list[str] | None = None

class NoteResponse(NoteBase):
    id: int
    user_id: int 
    created_at: datetime
    updated_at: datetime | None = None
    author: UserPublic
    tags: list[TagResponsePrivate]
    files: list[NoteFileResponse]
    model_config = ConfigDict(
        from_attributes=True
    )
    
class PaginatedNoteResponse(BaseModel):
    notes: list[NoteResponse]
    total: int
    skip: int
    limit: int
    has_more: bool

