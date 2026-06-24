from __future__ import annotations
from datetime import UTC, datetime
from sqlalchemy import DateTime, ForeignKey, Table, Integer, String, Text, Boolean, Column
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.database import Base
from app.config import settings
from app.services.image_utils import DEFAULT_PROFILE_IMAGE
from pydantic import computed_field

note_tags = Table('note_tags', Base.metadata,
    Column('note_id', ForeignKey('notes.id'), primary_key=True),
    Column('tag_id', ForeignKey('tag.id'), primary_key=True)
)

class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False) 
    image_file: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        default=DEFAULT_PROFILE_IMAGE,
        server_default=DEFAULT_PROFILE_IMAGE,
    )
    password_hash: Mapped[str] =  mapped_column(String(200), nullable=False) 
    notes: Mapped[list[Notes]] = relationship(
        back_populates="author", 
        cascade="all, delete-orphan",
        )
    # This creates a one to many relationship, that backpopulates(link to) the author field in Notes class
    # By defining the field before the other model you are effectily creating a foward reference 
    tags: Mapped[list[Tag]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan", 
    )
    
    reset_tokens: Mapped[list[PasswordResetToken]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan"
    )
    
    @computed_field
    @property 
    def image_path(self) -> str:
        return f"https://{settings.s3_bucket_name}.s3.{settings.s3_region}.amazonaws.com/profile_pics/{self.image_file}"

class Notes(Base):
    __tablename__ = "notes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    title: Mapped[str] = mapped_column(String(96), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), 
        nullable=False,
        index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default = lambda: datetime.now(UTC)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default = lambda: datetime.now(UTC),
        onupdate = lambda: datetime.now(UTC)
    )
    is_pinned: Mapped[bool] = mapped_column(Boolean, nullable=False)
    author: Mapped[User] = relationship(back_populates="notes")
    tags: Mapped[list[Tag]] = relationship("Tag", secondary="note_tags", back_populates="notes")
    files: Mapped[list[NoteFile]] = relationship(back_populates="note", cascade="all, delete-orphan")

class NoteFile(Base):
    __tablename__ = "note_files"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    note_id: Mapped[int] = mapped_column(
        ForeignKey("notes.id", ondelete="CASCADE"), 
        nullable=False, 
        index=True
    )
    stored_name: Mapped[str] = mapped_column(String(200), unique=True, nullable=False)
    file_type: Mapped[str] = mapped_column(String(200), unique=False, index=False)
    original_name: Mapped[str] = mapped_column(String(200), unique=False, index=False)
    note: Mapped[Notes] = relationship(back_populates="files")

class Tag(Base):
    __tablename__ = "tag"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(32), nullable=False)
    notes: Mapped[list[Notes]] = relationship("Notes", secondary="note_tags", back_populates="tags")
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id"), 
        nullable=False, 
        index=True
    )
    user: Mapped[User] = relationship(back_populates="tags") 

class PasswordResetToken(Base):
    __tablename__ = "password_reset_token"
    
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), 
        default=lambda: datetime.now(UTC)
    )
    
    user: Mapped[User] =  relationship(back_populates="reset_tokens")
