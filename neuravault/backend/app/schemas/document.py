"""
Document request/response schemas for API validation.
"""
from pydantic import BaseModel, Field, validator
from typing import List, Optional, Dict, Any
from uuid import UUID
from datetime import datetime


class BulkDeleteRequest(BaseModel):
    """Request schema for bulk document deletion."""
    document_ids: List[UUID] = Field(..., min_items=1, max_items=100, description="List of document IDs to delete")

    @validator('document_ids')
    def validate_unique_ids(cls, v):
        if len(v) != len(set(v)):
            raise ValueError('Duplicate document IDs are not allowed')
        return v


class BulkTagRequest(BaseModel):
    """Request schema for bulk document tagging."""
    document_ids: List[UUID] = Field(..., min_items=1, max_items=100, description="List of document IDs to tag")
    tags: List[str] = Field(..., min_items=1, max_items=20, description="List of tags to apply")

    @validator('document_ids')
    def validate_unique_ids(cls, v):
        if len(v) != len(set(v)):
            raise ValueError('Duplicate document IDs are not allowed')
        return v

    @validator('tags')
    def validate_tags(cls, v):
        # Remove duplicates and empty strings
        cleaned = [tag.strip() for tag in v if tag.strip()]
        if not cleaned:
            raise ValueError('At least one valid tag is required')
        if len(cleaned) != len(set(cleaned)):
            raise ValueError('Duplicate tags are not allowed')
        # Validate tag format
        for tag in cleaned:
            if len(tag) > 50:
                raise ValueError(f'Tag "{tag}" exceeds maximum length of 50 characters')
            if not tag.replace('-', '').replace('_', '').replace(' ', '').isalnum():
                raise ValueError(f'Tag "{tag}" contains invalid characters')
        return cleaned


class BulkExportRequest(BaseModel):
    """Request schema for bulk document export."""
    document_ids: List[UUID] = Field(..., min_items=1, max_items=100, description="List of document IDs to export")
    format: str = Field('json', description="Export format (json, csv, markdown)")

    @validator('document_ids')
    def validate_unique_ids(cls, v):
        if len(v) != len(set(v)):
            raise ValueError('Duplicate document IDs are not allowed')
        return v

    @validator('format')
    def validate_format(cls, v):
        allowed_formats = {'json', 'csv', 'markdown'}
        if v.lower() not in allowed_formats:
            raise ValueError(f'Format must be one of: {", ".join(allowed_formats)}')
        return v.lower()


class BulkOperationResponse(BaseModel):
    """Response schema for bulk operations."""
    success: bool
    processed: int
    failed: int
    errors: Optional[List[Dict[str, Any]]] = None
    message: str


class DocumentUploadResponse(BaseModel):
    """Response schema for document upload."""
    document_id: str
    filename: str
    status: str
    message: str


class DocumentResponse(BaseModel):
    """Response schema for document details."""
    id: UUID
    vault_id: UUID
    user_id: UUID
    title: str
    source_type: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    meta: Optional[Dict[str, Any]]

    class Config:
        from_attributes = True
