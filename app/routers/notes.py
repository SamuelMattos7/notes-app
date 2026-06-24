from typing import Annotated
from app.schemas.note import NoteCreate, NoteUpdate, NoteResponse, PaginatedNoteResponse
from app.schemas.note_file import NoteFileResponse
from fastapi import APIRouter, Depends, HTTPException, status, Query, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool
from app.services.file_utils import process_note_files, delete_note_file, upload_note_file,  generate_presigned_download_url
from sqlalchemy.orm import selectinload
from app.models import note as models
from sqlalchemy import select, func
from app.db.database import get_db
from app.auth import CurrentUser
from app.config import settings
from botocore.exceptions import ClientError

router = APIRouter()

@router.post("", response_model=NoteResponse, status_code=status.HTTP_201_CREATED) # funcionaba/ async good
async def create_note(note: NoteCreate, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):

    user_tags = []
    
    for tag_name in note.tags:
        
        result = await db.execute(
            select(models.Tag)
            .where(
                models.Tag.name == tag_name,
                models.Tag.user_id == current_user.id    
            )
        )
        
        tag = result.scalars().first()
        
        if not tag:
            tag = models.Tag(
                name = tag_name,
                user_id = current_user.id
            )
            
            db.add(tag)
            await db.flush()
        
        user_tags.append(tag)

    new_note = models.Notes(
        title = note.title,
        user_id = current_user.id,
        content = note.content,
        is_pinned = note.is_pinned,
        tags = user_tags,
        files = []
    )

    db.add(new_note)
    await db.commit()
    await db.refresh(new_note, ["author", "tags"])
    
    return new_note

@router.get("/{user_id}", response_model=PaginatedNoteResponse) #funcionaba / async good
async def get_all_user_notes(
    current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)], 
    skip: Annotated[int, Query(ge=0)] = 0, #Adds constraints in the case of skip it means ge(greater or equal to 0) & and the default is zero
    limit: Annotated[int, Query(ge=1, le=100)] = 10 #Adds constraints in the case of skip it means le(less or equal to 100) defaults equal to 10
):

    result = await db.execute(select(models.User).where(models.User.id == current_user.id))    
    user = result.scalars().first() 
    if user.id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorized to see this user notes"
        )
        
    count_result = await db.execute(select(func.count()).select_from(models.Notes))
    
    total = count_result.scalar() or 0

    result = await db.execute(
        select(models.Notes)
        .options(selectinload(models.Notes.author), selectinload(models.Notes.tags), selectinload(models.Notes.files))
        .where(models.Notes.user_id == current_user.id)
        .order_by(models.Notes.created_at)
        .offset(skip)
        .limit(limit)
    )

    notes = result.scalars().all()
    
    has_more = skip + len(notes) < total
    
    return PaginatedNoteResponse(
        notes =[NoteResponse.model_validate(note) for note in notes],
        total=total,
        skip=skip,
        limit=limit,
        has_more=has_more
    )

@router.get("/note/{note_id}", response_model=NoteResponse) # funcionaba / async good
async def get_note(note_id: int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Notes)
        .options(selectinload(models.Notes.author), selectinload(models.Notes.tags), selectinload(models.Notes.files))
        .where(models.Notes.id == note_id, models.Notes.user_id == current_user.id)
    )

    note = result.scalars().first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    if note.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to see this note"
        )

    return note

@router.patch("/{note_id}", response_model=NoteResponse, status_code=status.HTTP_200_OK) #funcionaba/async good 
async def update_note_partial(note_id: int, note_data: NoteUpdate, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Notes)
        .options(selectinload(models.Notes.author), selectinload(models.Notes.tags), selectinload(models.Notes.files))
        .where(models.Notes.id == note_id)
    )

    note = result.scalars().first()

    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="note was not found"
        )
    
    if note.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to edit this note"
        )
    
    if note_data.tags is not None:
        
        tags = []
        
        for name in note_data.tags:
            result = await db.execute(
                select(models.Tag)
                .where(models.Tag.name == name, models.Tag.user_id == current_user.id)
            )
            tag =  result.scalars().first()
            if not tag:
                tag = models.Tag(name=name, user_id=current_user.id)
                db.add(tag)
                await db.flush()
            tags.append(tag)
        
        note.tags = tags
    

    # if a client was to sent title = new title and that's all they sent 
    update_data = note_data.model_dump(exclude_unset=True, exclude={'tags'})
    # then pydantic without exclude = true. pydantic would include all fields with their default

    for field, value in update_data.items():
        setattr(note, field, value)

    await db.commit()
    refresh = await db.execute(
        select(models.Notes)
        .options(selectinload(models.Notes.author), selectinload(models.Notes.tags))
        .where(models.Notes.id == note.id)
    )
    return refresh.scalars().first()

@router.delete("/{note_id}", status_code=status.HTTP_204_NO_CONTENT) # funciona
async def delete_note(note_id: int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.Notes)
        .options(selectinload(models.Notes.files))
        .where(
            models.Notes.id == note_id, 
            models.Notes.user_id == current_user.id
        )
    )

    note = result.scalars().first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Note not found"
        )
    
    if note.user_id != current_user.id: 
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to edit this note"
        )
        
    for file in note.files:
        await delete_note_file(file.stored_name)

    await db.delete(note)
    await db.commit()

@router.post("/{note_id}/files", status_code=status.HTTP_201_CREATED, response_model=NoteFileResponse)
async def upload_note_files(note_id: int, current_user: CurrentUser, file: UploadFile, db:Annotated[AsyncSession, Depends(get_db)]):
        
    result = await db.execute(
        select(models.Notes).where(
            models.Notes.id == note_id, models.Notes.user_id == current_user.id
        )
    )    
    
    note = result.scalars().first()
    
    if not note:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Couldn't found users note"
        )
    
    if current_user.id != note.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You're not authorized to upload files for this note"
        )
        
    content = await file.read()
    
    if len(content) > settings.max_upload_size_bytes: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail= f"Your upload exceeds the maximum file size of {settings.max_upload_size_bytes // (1024 * 1024)}MB"
        )
    
    try:
        processed_bytes, new_filename = await run_in_threadpool(
            process_note_files, content, file.filename
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
        
    try:
        await upload_note_file(processed_bytes, new_filename, file.content_type)
    except ClientError as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload file. Please try again"
        ) from err
    
    new_file = models.NoteFile(
        note_id = note.id,
        stored_name = new_filename,
        file_type = file.content_type,
        original_name = file.filename
    )
    
    db.add(new_file)
    await db.commit()
    await db.refresh(new_file)
    
    return new_file

@router.get("/files/{file_id}/download")
async def download_note_file(file_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.NoteFile)
        .join(models.Notes, models.NoteFile.note_id == models.Notes.id)                      
        .where(
            models.NoteFile.id == file_id,
            models.Notes.user_id == current_user.id
        ))
    
    file = result.scalars().first()
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="File not found"
        )
    
    try: 
        url = await generate_presigned_download_url(file.stored_name, file.original_name, 300)
    except ClientError as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=str(e)
        )
    
    return {"download_url": url}

@router.delete("/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_note_files(file_id: int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    result = await db.execute(
        select(models.NoteFile)
        .join(models.Notes, models.NoteFile.note_id == models.Notes.id)
        .where(
            models.NoteFile.id == file_id, 
            models.Notes.user_id == current_user.id
        )
    )
    
    file = result.scalars().first()
    
    if not file:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="That file does not exist"
        )
    
    await delete_note_file(file.stored_name)
    
    await db.delete(file)
    await db.commit()
    