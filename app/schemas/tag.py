from pydantic import BaseModel, ConfigDict, Field, EmailStr 

class TagBase(BaseModel):
    name: str = Field(min_length=3, max_length=40)

class TagCreate(TagBase):
    user_id: int #Temporary

class TagUpdate(TagBase):
    pass

class TagResponse(TagBase):
    
    model_config = ConfigDict(
        from_attributes=True
    )
    
class TagResponsePrivate(TagBase):
    id: int
    model_config = ConfigDict(
        from_attributes=True
    )