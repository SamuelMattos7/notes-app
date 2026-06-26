"""profile picture default

Revision ID: c4a9b2d8f001
Revises: b17f49d2ac10
Create Date: 2026-06-09 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c4a9b2d8f001"
down_revision: Union[str, Sequence[str], None] = "b17f49d2ac10"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("ALTER TABLE users DROP CONSTRAINT IF EXISTS users_image_file_key")
    op.execute("UPDATE users SET image_file = 'default.png' WHERE image_file IS NULL")
    op.alter_column(
        "users",
        "image_file",
        existing_type=sa.String(length=200),
        nullable=False,
        server_default="default.png",
    )


def downgrade() -> None:
    op.alter_column(
        "users",
        "image_file",
        existing_type=sa.String(length=200),
        nullable=False,
        server_default=None,
    )
    op.create_unique_constraint("users_image_file_key", "users", ["image_file"])
