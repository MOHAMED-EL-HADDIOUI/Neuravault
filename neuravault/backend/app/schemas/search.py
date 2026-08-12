"""
Pydantic schemas for search API endpoints.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


class SearchFilters(BaseModel):
    """Filters for semantic search."""
    source_type: Optional[List[str]] = Field(None, description="Filter by source types (pdf, note, url, etc.)")
    date_from: Optional[datetime] = Field(None, description="Filter documents from this date")
    date_to: Optional[datetime] = Field(None, description="Filter documents until this date")
    tags: Optional[List[str]] = Field(None, description="Filter by tag names")
    min_similarity: Optional[float] = Field(0.5, ge=0.0, le=1.0, description="Minimum similarity threshold")

    @field_validator('source_type')
    @classmethod
    def validate_source_types(cls, v):
        if v is None:
            return v
        allowed = {'pdf', 'docx', 'txt', 'md', 'note', 'url', 'image', 'audio', 'video', 'webclip', 'email'}
        invalid = set(v) - allowed
        if invalid:
            raise ValueError(f"Invalid source types: {invalid}. Allowed: {allowed}")
        return v


class SearchRequest(BaseModel):
    """Request model for semantic search."""
    query: str = Field(..., min_length=1, max_length=500, description="Search query")
    vault_id: str = Field(..., description="Vault ID to search in")
    top_k: int = Field(10, ge=1, le=100, description="Number of results to return")
    filters: Optional[SearchFilters] = Field(None, description="Optional filters")

    @field_validator('query')
    @classmethod
    def validate_query(cls, v):
        if not v or not v.strip():
            raise ValueError("Query cannot be empty")
        return v.strip()


class SearchResultItem(BaseModel):
    """Single search result item."""
    chunk_id: str
    document_id: str
    document_title: str
    content: str
    source_type: str
    similarity: float = Field(ge=0.0, le=1.0)
    metadata: dict = Field(default_factory=dict)


class SearchResponse(BaseModel):
    """Response model for semantic search."""
    results: List[SearchResultItem]
    total: int = Field(ge=0)
    query: str
    filters_applied: Optional[SearchFilters] = None
