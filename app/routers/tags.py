from typing import Annotated
from app.schemas.tag import TagCreate, TagUpdate, TagResponse, TagResponsePrivate
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models import note as models
from app.db.database import get_db
from sqlalchemy import select
from app.auth import CurrentUser

router = APIRouter()

@router.get("", response_model=TagResponse)
async def get_tag(tag_id: int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Tag).where(models.Tag.id == tag_id)
    )

    tag = result.scalars().first()
    
    if not tag: 
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="Note wasn't found"
        )
        
    if tag.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorized to see this users tag"
        )

    return tag

@router.get("/all-tags", response_model=list[TagResponsePrivate])
async def get_all_user_tags(current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Tag).where(models.Tag.user_id == current_user.id)
    )
   
    tags = result.scalars().all()
    
    return tags

@router.post("", response_model=TagResponse, status_code=status.HTTP_201_CREATED) # funciona
async def create_tag(tag: TagCreate, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    new_tag = models.Tag(
        name = tag.name,
        user_id = current_user.id
    )

    db.add(new_tag)
    await db.commit()
    await db.refresh(new_tag)

    return new_tag

@router.patch("/{tag_id}", response_model=TagResponse, status_code=status.HTTP_200_OK)
async def partial_tag_update(tag_id: int, tag_data: TagUpdate, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):

    result = await db.execute(
        select(models.Tag).where(models.Tag.id == tag_id)
    )

    tag = result.scalars().first()

    if not tag:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="tag was not found"
        )
    
    if tag.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorized to edit this note"
        )
    
    update_data = tag_data.model_dump(exclude_unset=True)

    for field, value in update_data.items():
        setattr(tag, field, value)

    await db.commit()
    await db.refresh(tag)
    return tag

@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT) # 
async def delete_tag(tag_id: int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Tag).where(
            models.Tag.id == tag_id, 
            models.Tag.user_id == current_user.id
        )
    )

    tag = result.scalars().first()
    
    if tag.user_id != current_user.id: 
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorized to delete this tag"
        )

    await db.delete(tag)
    await db.commit()