import uuid
from io import BytesIO
from pathlib import Path
from starlette.concurrency import run_in_threadpool
from app.config import settings
import boto3

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png",
    ".pdf",
    ".docx",
    ".txt"
}

def _get_s3_client():
    return boto3.client(
        "s3",
        region_name=settings.s3_region,
        aws_access_key_id=(
            settings.s3_access_key_id.get_secret_value()
            if settings.s3_access_key_id
            else None
        ),
        aws_secret_access_key=(
            settings.s3_secret_access_key.get_secret_value()
            if settings.s3_secret_access_key
            else None
        ),
        endpoint_url=settings.s3_endpoint_url
    )

def process_note_files(content: bytes, original_filename: str) -> tuple[bytes, str]:
    
    extension = Path(original_filename).suffix.lower()
    
    if extension not in ALLOWED_EXTENSIONS:
        raise ValueError("Invalid file extension")
    
    filename = f"{uuid.uuid4().hex}{extension}"
    
    return content, filename

def _generate_presigned_download_url(key: str, original_name: str, expires_in: int) -> str:
    s3 = _get_s3_client()
    return s3.generate_presigned_url(
        "get_object",
        Params = {
            "Bucket": settings.s3_bucket_name,
            "Key": key,
            "ResponseContentDisposition": f'attachment; filename="{original_name}"'
        },
        ExpiresIn = expires_in,
    )
    
def _upload_to_s3(file_bytes: bytes, key: str, content_type: str):
    s3 = _get_s3_client()
    s3.upload_fileobj(
        BytesIO(file_bytes),
        settings.s3_bucket_name,
        key,
        ExtraArgs={"ContentType":content_type}
    )
    
def _delete_from_s3(key: str) -> None:
    s3 = _get_s3_client()
    s3.delete_object(Bucket=settings.s3_bucket_name, Key=key)

async def upload_note_file(file_bytes: bytes, filename: str, content_type:str) -> None:
    key = f"note_files/{filename}"
    await run_in_threadpool(_upload_to_s3, file_bytes, key, content_type)
    
async def delete_note_file(filename: str) -> None:
    key = f"note_files/{filename}"
    await run_in_threadpool(_delete_from_s3, key)    

async def generate_presigned_download_url(filename: str, original_name: str, expires_in: int) -> str:
    key = f"note_files/{filename}"
    return await run_in_threadpool(_generate_presigned_download_url, key, original_name, expires_in)
    
"""
def delete_note_file(filename: str | None) -> None:
    
    if filename is None: 
        return
    
    filepath = NOTE_FILES_DIR / filename
    if filepath.exists():
        filepath.unlink()
"""