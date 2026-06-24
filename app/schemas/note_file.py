from pydantic import BaseModel, ConfigDict, Field, EmailStr 
from datetime import datetime

class NoteFileResponse(BaseModel):
    id: int
    original_name: str
    file_type: str
    model_config = ConfigDict(from_attributes=True)