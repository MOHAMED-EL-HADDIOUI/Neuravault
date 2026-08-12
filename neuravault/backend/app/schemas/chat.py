"""
Pydantic schemas for chat API endpoints.
"""
from pydantic import BaseModel, Field, field_validator
from typing import Optional, List
from datetime import datetime


class ChatSessionCreate(BaseModel):
    """Request to create a new chat session."""
    vault_id: str = Field(..., description="Vault ID for the chat session")
    title: Optional[str] = Field(None, max_length=200, description="Optional session title")


class ChatSessionResponse(BaseModel):
    """Response for chat session creation."""
    session_id: str
    vault_id: str
    title: Optional[str]
    created_at: Optional[datetime]


class ChatMessageRequest(BaseModel):
    """Request to send a chat message."""
    content: str = Field(..., min_length=1, max_length=2000, description="Message content")
    stream: bool = Field(False, description="Enable streaming response")

    @field_validator('content')
    @classmethod
    def validate_content(cls, v):
        if not v or not v.strip():
            raise ValueError("Message content cannot be empty")
        return v.strip()


class ChatSource(BaseModel):
    """Citation source for chat response."""
    source_number: int
    document_id: str
    document_title: str
    content_preview: str
    similarity: Optional[float] = None


class ChatMessageResponse(BaseModel):
    """Response for chat message."""
    message_id: str
    role: str
    content: str
    sources: List[ChatSource] = Field(default_factory=list)
    created_at: Optional[datetime]
    metadata: Optional[dict] = None


class ChatHistoryResponse(BaseModel):
    """Response for chat history."""
    messages: List[ChatMessageResponse]
    session_id: str
    total: int
