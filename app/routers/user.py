from typing import Annotated
from app.auth import create_access_token, hash_password, verify_password, CurrentUser, generate_reset_token, hash_reset_token
from app.schemas.user import UserCreate, UserUpdate, UserPublic, UserPrivate, Token
from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks, UploadFile
from app.schemas.password import ForgotPasswordRequest, ResetPasswordRequest, ChangePasswordRequest
from app.services.email_utils import send_password_reset_email
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import timedelta, UTC, datetime
from sqlalchemy import delete as sql_delete
from PIL import UnidentifiedImageError
from starlette.concurrency import run_in_threadpool
from app.services.image_utils import DEFAULT_PROFILE_IMAGE, process_profile_img, upload_profile_image, delete_profile_image
from sqlalchemy.orm import selectinload
from app.models import note as models
from sqlalchemy import select, func
from app.db.database import get_db
from app.config import settings

from botocore.exceptions import ClientError

router = APIRouter()

@router.post("", response_model=UserPrivate, status_code=status.HTTP_201_CREATED) #funciona
async def create_user(user: UserCreate, db: Annotated[AsyncSession, Depends(get_db)]):
    #DEPENDENCY INJECTION TELLS FASTAPI before running this function, call get_db and pass the reselt as the db parameter
    
    result = await db.execute(
        select(models.User).where(func.lower(models.User.username) == user.username.lower())
    )

    existing_user = result.scalars().first()

    if existing_user: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="That username already exists"
        )
    
    result = await db.execute(
        select(models.User).where(func.lower(models.User.email) == user.email.lower())
    )

    existing_email = result.scalars().first()

    if existing_email: 
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="That email already exists"
        )

    new_user = models.User(
        username = user.username,
        email = user.email.lower(),
        password_hash = hash_password(user.password),
    )

    db.add(new_user) # Stages the insert
    await db.commit() # executes and saves to the database
    await db.refresh(new_user) # reloads the object from the database

    return new_user

@router.post("/token", response_model=Token)
async def login_for_token_access(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()], 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(
        select(models.User).where(
            func.lower(models.User.email) == form_data.username.lower(),
        )
    )
    
    user = result.scalars().first()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    access_token_expires = timedelta(minutes=settings.access_token_expire_minutes)
    access_token = create_access_token(
        data={"sub": str(user.id)},
        expires_delta=access_token_expires
    ) 
    
    return Token(access_token=access_token, token_type="bearer")

@router.get("/me", response_model=UserPrivate)
async def get_current_user(current_user: CurrentUser):
    return current_user

@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
async def forgot_password(
    request_data: ForgotPasswordRequest,
    background_tasks: BackgroundTasks,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    result = await db.execute(
        select(models.User).where(
            func.lower(models.User.email) == request_data.email.lower()
        )
    )
    
    user = result.scalars().first()
        
    if user:
        await db.execute(
            sql_delete(models.PasswordResetToken).where(
                models.PasswordResetToken.user_id == user.id
            )
        )
        
    token = generate_reset_token()
    token_hash = hash_reset_token(token)
    expires_at = datetime.now(UTC) + timedelta(
        minutes=settings.reset_token_expire_minutes
    )
    
    reset_token = models.PasswordResetToken(
        user_id = user.id,
        token_hash = token_hash,
        expires_at=expires_at
    )
    
    db.add(reset_token)
    await db.commit()
    
    background_tasks.add_task(
        send_password_reset_email,
        to_email=user.email,
        username=user.username,
        token=token,
    )
    
    return {
        "message": "If an account exist with this email, you will recieve password reset instructions"
    }
    
@router.post("/reset-password", status_code=status.HTTP_202_ACCEPTED)
async def reset_password(
    request_data: ResetPasswordRequest, 
    db: Annotated[AsyncSession, Depends(get_db)]
):
    token_hash = hash_reset_token(request_data.token)
    
    result = await db.execute(
        select(models.PasswordResetToken).where(
            models.PasswordResetToken.token_hash == token_hash
        )
    )
    
    reset_token = result.scalars().first()
    
    if not reset_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
        
    if reset_token.expires_at < datetime.now(UTC):
        await db.delete(reset_token)
        await db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
    
    result = await db.execute(
        select(models.User).where(models.User.id == reset_token.user_id)
    )
    
    user = result.scalars().first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired reset token"
        )
        
    user.password_hash = hash_password(request_data.new_password)
    
    await db.execute(
        sql_delete(models.PasswordResetToken).where(
            models.PasswordResetToken.user_id == user.id
        )
    )
    
    await db.commit()
    return {
        "message":"Password reset sucessfully. You can log in with your new password"
    }
    
@router.patch("/me/password", status_code=status.HTTP_200_OK)
async def change_password(
    password_data: ChangePasswordRequest,
    current_user: CurrentUser,
    db: Annotated[AsyncSession, Depends(get_db)]
):
    if not verify_password(password_data.current_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect"
        )
        
    current_user.password_hash = hash_password(password_data.new_password)
    
    await db.execute(
        sql_delete(models.PasswordResetToken).where(
            models.PasswordResetToken.user_id == current_user.id,
        )
    )
    
    await db.commit()
    return {
        "message":"Password changed sucessfully"
    }

"""
@router.get("/me", response_model=UserResponse)
async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)], 
    db:Annotated[AsyncSession, Depends(get_db)]
):
    Get the currently authenticated user
    
    user_id = verify_access_token(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Validate user_id is a valid integer (this is for defense against malformed JWT)
    
    try:
        int_user_id = int(user_id)
    except (TypeError, ValueError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"},
        )
        
    result = await db.execute(
        select(models.User).where(models.User.id == int_user_id)
    )
    
    user = result.scalars().first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    return user"""

@router.get("/{user_id}", response_model=UserPublic) #funciona
async def get_user(user_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):

    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user"
        )

    result = await db.execute(
        select(models.User).where(models.User.id == user_id)
    )

    user = result.scalars().first()

    if user: 
        return user
   
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND, 
        detail="User not found"
    )

@router.patch("/{user_id}", response_model=UserPrivate)
async def update_user(user_id:int, user_update: UserUpdate, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Not authorized to update this user"
        )
    
    result = await db.execute(
        select(models.User).where(models.User.id == user_id)
    )

    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail="User was not found"
        )
    
    if user_update.username is not None and user_update.username.lower() != user.username.lower():
        
        result = await db.execute(
            select(models.User).where(
                func.lower(models.User.username) == user_update.username.lower()
            )
        )
        
        existing_user = result.scalars().first()
        
        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Username already exist"
            )
        
    if user_update.email is not None and user_update.email.lower() != user.email.lower():
        result = await db.execute(
            select(models.User).where(
                func.lower(models.User.email) == user_update.email.lower()
            )
        )        

        existing_email = result.scalars().first()

        if existing_email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="Email already exist"
            )
    
    if user_update.username is not None:
        user.username = user_update.username
    if user_update.email is not None:
        user.email = user_update.email.lower()

    await db.commit()
    await db.refresh(user)
    return user 

@router.patch("/{user_id}/picture", response_model=UserPrivate)
async def upload_profile_pic(user_id: int, file: UploadFile, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    
    if current_user.id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to change this profile pic"
        )
        
    content = await file.read()
    
    if len(content) > settings.max_upload_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Your uplod has surpassed the maximum supported size {settings.max_upload_size_bytes // (1024*1024)}MB"
        )
    
    try:
        processed_bytes, new_filename = await run_in_threadpool(
            process_profile_img, content
        )
    except UnidentifiedImageError as err:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid img file. Please uploud a valid image (JPEG, PNG, GIF, WebP)."
        ) from err
    
    # Upload to s3 (also runs in threadpool via async wrapper)    
    try:
        await upload_profile_image(processed_bytes, new_filename)
    except ClientError as err:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to upload image. Please try again."
        ) from err
        
    old_filename =  current_user.image_file
    
    current_user.image_file = new_filename
    
    await db.commit()
    await db.refresh(current_user)
    
    if old_filename:
       await delete_profile_image(old_filename)
        
    return current_user
    
@router.delete("/{user_id}/delete_picture", response_model=UserPrivate)
async def delete_profile_pic(user_id: int, current_user: CurrentUser, db: Annotated[AsyncSession, Depends(get_db)]):
    
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user's profile pic"
        )
        
    old_filename = current_user.image_file
    
    if old_filename == DEFAULT_PROFILE_IMAGE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="There's no profile image to delete"
        )
        
    current_user.image_file = DEFAULT_PROFILE_IMAGE
    await db.commit()
    await db.refresh(current_user)
    
    await delete_profile_image(old_filename)
    
    return current_user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(user_id:int, current_user: CurrentUser, db:Annotated[AsyncSession, Depends(get_db)]):
    
    if user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Not authorized to delete this user"
        )
    
    result = await db.execute(
        select(models.User).where(models.User.id == user_id)
    )

    user = result.scalars().first()

    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Couldn't find the user"
        )
        
    old_filename = user.image_file
    
    await db.delete(user)
    await db.commit()
    
    if old_filename:
        await delete_profile_image(old_filename)
