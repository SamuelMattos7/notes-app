from typing import Annotated
from contextlib import asynccontextmanager
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.exception_handlers import (
    http_exception_handler, 
    request_validation_exception_handler
)
from fastapi import FastAPI, Request, Response, HTTPException, status,Depends
from fastapi.middleware.cors import CORSMiddleware
from starlette.exceptions import HTTPException as StarletteHTTPException
from app.db.database import engine, get_db
from sqlalchemy.ext.asyncio import AsyncSession
from app.routers import notes, user, tags
from sqlalchemy.orm import selectinload
from app.models import note as models
from sqlalchemy import select
from mangum import Mangum

@asynccontextmanager
async def lifespan(_app: FastAPI):
    yield
    #shutdown
    await engine.dispose()

app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://dk8689nii2uzq.cloudfront.net"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

handler = Mangum(app)

app.include_router(user.router, prefix="/api/users", tags=["users"])
app.include_router(notes.router, prefix="/api/notes", tags=["notes"])
app.include_router(tags.router, prefix="/api/tags", tags=["tags"])

@app.get("/", include_in_schema=False, name="home")
@app.get("/notes", include_in_schema=False, name="notes")
async def home(request: Request, db: Annotated[AsyncSession, Depends(get_db)]):
    result = await db.execute(select(models.Notes).options(selectinload(models.Notes.author)))
    notes = result.scalars().all()
    return notes

"""
@app.exception_handlers(StarletteHTTPException)
async def general_http_exception_handler(request: Request, exception: StarletteHTTPException):
    
    if request.url.path.startswith("/api"):
        return await http_exception_handler(request, exception)
    
    message = (
        exception.detail
        if exception.detail
        else "An error occurred. Please check your request"
    )
"""

"""
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exception: RequestValidationError):
    
    if request.url.path.startswith("/api"):
        return await request_validation_exception_handler(request, exception)
"""
