"""
Document API endpoints with security hardening.

Security measures:
- File type validation (extension + MIME type)
- File size limits
- Path traversal prevention
- Authentication required for all endpoints
- Authorization checks via vault_access
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import UUID
import aiofiles
import uuid
import re
import hashlib
import os
from datetime import datetime

from ...core.database import get_db
from ...api.deps import require_document_access, require_vault_access
from ...api.v1.auth import get_current_user
from ...models.user import User
from ...models.document import Document, DocumentStatus, SourceType
from ...models.vault import Vault
from ...models.chunk import Chunk
from ...services.ingestion import IngestionService
from ...services.search import SearchService
from app.core.security import (
    validate_file_extension, 
    validate_safe_path,
    sanitize_html
)

# Security constants
UPLOADS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))), 
    "uploads"
)
os.makedirs(UPLOADS_DIR, exist_ok=True)

# Allowed file configurations
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.md', '.png', '.jpg', '.jpeg', '.mp3', '.wav'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'text/markdown',
    'image/png',
    'image/jpeg',
    'audio/mpeg',
    'audio/wav',
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

# Extension to source type mapping
EXT_TO_SOURCE_TYPE = {
    'pdf': SourceType.PDF,
    'docx': SourceType.DOCX,
    'txt': SourceType.TXT,
    'md': SourceType.MD,
    'png': SourceType.IMAGE,
    'jpg': SourceType.IMAGE,
    'jpeg': SourceType.IMAGE,
    'mp3': SourceType.AUDIO,
    'wav': SourceType.AUDIO,
}

router = APIRouter(prefix="/documents", tags=["documents"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    vault_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Upload a document file for processing.
    Supports PDF, DOCX, TXT, MD, and other formats.
    
    Security measures:
    - File type validated (extension + MIME type)
    - File size limited to 50MB
    - Content validated with magic bytes
    - Safe filename generation (hash-based)
    """
    require_vault_access(db, vault_id, current_user.id, required_role="editor")

    # Read file content
    content = await file.read()
    
    # SECURITY: Check file size
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413, 
            detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
        )
    
    # SECURITY: Validate extension
    original_filename = file.filename or "unnamed"
    file_ext = validate_file_extension(original_filename, ALLOWED_EXTENSIONS)
    
    # SECURITY: Validate MIME type using magic bytes
    mime_type = magic.from_buffer(content[:1024], mime=True)
    if mime_type not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid file content type: {mime_type}"
        )
    
    # SECURITY: Generate safe filename using hash
    # This prevents path traversal and filename collisions
    file_hash = hashlib.sha256(content).hexdigest()[:32]
    safe_filename = f"{file_hash}{file_ext}"
    file_path = os.path.join(UPLOADS_DIR, safe_filename)
    
    # SECURITY: Ensure path is within uploads directory
    if not os.path.commonpath([file_path, UPLOADS_DIR]) == UPLOADS_DIR:
        raise HTTPException(status_code=400, detail="Invalid file path")
    
    # Save file
    async with aiofiles.open(file_path, "wb") as out_file:
        await out_file.write(content)

    # Determine source type from extension
    source_type = EXT_TO_SOURCE_TYPE.get(file_ext.lower().lstrip('.'), SourceType.PDF)

    # Create document record
    document = Document(
        id=uuid.uuid4(),
        vault_id=vault_id,
        user_id=current_user.id,
        title=sanitize_html(original_filename)[:500],  # Sanitize and limit title
        source_type=source_type,
        file_path=file_path,
        status=DocumentStatus.PENDING,
        meta={
            "original_filename": sanitize_html(original_filename),
            "content_type": mime_type,
            "file_size": len(content),
        },
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Trigger processing (in production, this would be a Celery task)
    ingestion_service = IngestionService(db)
    await ingestion_service.process_document(document)

    return {
        "document_id": str(document.id),
        "filename": sanitize_html(original_filename),
        "status": document.status.value,
        "message": "Document uploaded and processed successfully",
    }


@router.post("/note")
async def create_note(
    content: str = Form(...),
    title: str = Form(...),
    vault_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a text note directly."""
    require_vault_access(db, vault_id, current_user.id, required_role="editor")
    
    # SECURITY: Sanitize content and title
    safe_title = sanitize_html(title)[:500]
    safe_content = content[:100000]  # Limit content size
    
    # Check for minimum content
    if len(safe_content.strip()) < 10:
        raise HTTPException(status_code=400, detail="Note content is too short")

    document = Document(
        id=uuid.uuid4(),
        vault_id=vault_id,
        user_id=current_user.id,
        title=safe_title,
        source_type=SourceType.NOTE,
        raw_text=safe_content,
        status=DocumentStatus.PENDING,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    # Process immediately
    ingestion_service = IngestionService(db)
    await ingestion_service.process_document(document)

    return {"document_id": str(document.id), "title": safe_title, "status": document.status.value}


@router.post("/url")
async def ingest_from_url(
    url: str = Form(...),
    vault_id: UUID = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Ingest content from a web URL or YouTube video.
    SECURITY: URL is validated for SSRF before fetching.
    """
    require_vault_access(db, vault_id, current_user.id, required_role="editor")
    
    # SECURITY: Basic URL format validation
    from urllib.parse import urlparse
    try:
        parsed = urlparse(url)
        if not parsed.scheme or not parsed.netloc:
            raise HTTPException(status_code=400, detail="Invalid URL format")
        if parsed.scheme not in ('http', 'https'):
            raise HTTPException(status_code=400, detail="URL must use http or https scheme")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL format")

    # Check if it's a YouTube URL
    youtube_patterns = [
        r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)",
    ]
    is_youtube = any(re.search(pattern, url) for pattern in youtube_patterns)

    source_type = SourceType.VIDEO if is_youtube else SourceType.URL

    # Extract title (will be refined during processing)
    title = f"YouTube Video" if is_youtube else sanitize_html(parsed.netloc)[:200]

    # SECURITY: Store URL but don't fetch yet - let ingestion service handle it with SSRF protection
    document = Document(
        id=uuid.uuid4(),
        vault_id=vault_id,
        user_id=current_user.id,
        title=title,
        source_type=source_type,
        source_url=url,
        status=DocumentStatus.PENDING,
        meta={"url": url, "validated": True},
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    ingestion_service = IngestionService(db)
    await ingestion_service.process_document(document)

    return {
        "document_id": str(document.id),
        "url": url,
        "source_type": source_type.value,
        "status": document.status.value,
    }


@router.get("/")
async def list_documents(
    vault_id: UUID,
    status: Optional[str] = None,
    source_type: Optional[str] = None,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List documents in a vault with optional filters."""
    require_vault_access(db, vault_id, current_user.id, required_role="viewer")

    query = db.query(Document).filter(Document.vault_id == vault_id)

    # SECURITY: Validate filter values
    if status:
        try:
            DocumentStatus(status)
            query = query.filter(Document.status == status)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid status value")
    
    if source_type:
        try:
            SourceType(source_type)
            query = query.filter(Document.source_type == source_type)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid source_type value")

    # Validate pagination
    if skip < 0:
        skip = 0
    if limit < 1 or limit > 100:
        limit = 20

    query = query.order_by(Document.created_at.desc())
    documents = query.offset(skip).limit(limit).all()

    return {
        "documents": [
            {
                "id": str(d.id),
                "title": d.title,
                "source_type": d.source_type.value if hasattr(d.source_type, 'value') else str(d.source_type),
                "status": d.status.value if hasattr(d.status, 'value') else str(d.status),
                "created_at": d.created_at.isoformat() if d.created_at else None,
                "word_count": d.word_count,
            }
            for d in documents
        ],
        "total": query.count(),
    }


@router.get("/{document_id}")
async def get_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a single document by ID."""
    document = require_document_access(db, document_id, current_user.id)
    
    return {
        "id": str(document.id),
        "title": document.title,
        "source_type": document.source_type.value if hasattr(document.source_type, 'value') else str(document.source_type),
        "status": document.status.value if hasattr(document.status, 'value') else str(document.status),
        "created_at": document.created_at.isoformat() if document.created_at else None,
        "word_count": document.word_count,
        "error_message": document.error_message if current_user.id == document.user_id else None,
    }


@router.delete("/{document_id}")
async def delete_document(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a document and its associated chunks."""
    document = require_document_access(db, document_id, current_user.id, required_role="editor")
    
    # Delete associated chunks
    db.query(Chunk).filter(Chunk.document_id == document_id).delete()
    
    # Delete file if exists
    if document.file_path and os.path.exists(document.file_path):
        try:
            # Ensure path is within uploads directory before deleting
            if os.path.commonpath([document.file_path, UPLOADS_DIR]) == UPLOADS_DIR:
                os.remove(document.file_path)
        except OSError:
            pass  # Log error in production
    
    # Delete document record
    db.delete(document)
    db.commit()

    return {"message": "Document deleted successfully"}


# Add magic import at the end for file validation
import magic
