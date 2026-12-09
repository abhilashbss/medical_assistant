import os
import shutil
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status, Request
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from api.visits.models import AsyncSessionLocal, Visit, VisitAttachment
from api.models.attachment import AttachmentMetadata
from typing import List

router = APIRouter()

UPLOAD_DIR = os.getenv("UPLOAD_DIR", "/tmp/opencode_uploads")
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_TYPES = {"application/pdf", "image/png", "image/jpeg", "text/plain"}

os.makedirs(UPLOAD_DIR, exist_ok=True)

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session

async def get_user_id(request: Request):
    user_id = request.headers.get("user_id")
    if not user_id:
        raise HTTPException(status_code=401, detail="User not authenticated")
    return user_id

async def verify_visit_ownership(visit_id: int, user_id: str, db: AsyncSession):
    result = await db.execute(select(Visit).where(Visit.id == visit_id, Visit.user_id == user_id))
    visit = result.scalar_one_or_none()
    if not visit:
        raise HTTPException(status_code=404, detail="Visit not found")
    return visit

@router.post("/visits/{visit_id}/attachments/", status_code=status.HTTP_201_CREATED, response_model=AttachmentMetadata)
async def upload_attachment(
    visit_id: int, 
    file: UploadFile = File(...), 
    user_id: str = Depends(get_user_id),
    db: AsyncSession = Depends(get_db)
):
    await verify_visit_ownership(visit_id, user_id, db)
    
    # Validate content type
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Invalid file type")
    
    # Validate size
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large")
    
    # Save file
    file_extension = os.path.splitext(file.filename)[1]
    storage_filename = f"{uuid.uuid4()}{file_extension}"
    storage_path = os.path.join(UPLOAD_DIR, storage_filename)
    
    with open(storage_path, "wb") as f:
        f.write(content)
    
    # Save to DB
    attachment = VisitAttachment(
        visit_id=visit_id,
        user_id=user_id,
        filename=file.filename,
        content_type=file.content_type,
        file_size=len(content),
        storage_path=storage_path
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    
    return attachment

@router.get("/visits/{visit_id}/attachments/", response_model=List[AttachmentMetadata])
async def list_attachments(
    visit_id: int, 
    user_id: str = Depends(get_user_id),
    db: AsyncSession = Depends(get_db)
):
    await verify_visit_ownership(visit_id, user_id, db)
    
    result = await db.execute(select(VisitAttachment).where(VisitAttachment.visit_id == visit_id))
    return result.scalars().all()

@router.get("/attachments/{attachment_id}", response_model=None)
async def get_attachment(
    attachment_id: int, 
    user_id: str = Depends(get_user_id),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(VisitAttachment).where(VisitAttachment.id == attachment_id))
    attachment = result.scalar_one_or_none()
    
    if not attachment or attachment.user_id != user_id:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    return FileResponse(attachment.storage_path)

@router.delete("/attachments/{attachment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_attachment(
    attachment_id: int, 
    user_id: str = Depends(get_user_id),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(VisitAttachment).where(VisitAttachment.id == attachment_id))
    attachment = result.scalar_one_or_none()
    
    if not attachment or attachment.user_id != user_id:
        raise HTTPException(status_code=404, detail="Attachment not found")
    
    # Delete physical file
    if os.path.exists(attachment.storage_path):
        os.remove(attachment.storage_path)
    
    # Delete DB record
    await db.delete(attachment)
    await db.commit()
    
    return None
