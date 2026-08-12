from sqlalchemy import (
    Column,
    String,
    Text,
    Integer,
    DateTime,
    ForeignKey,
    JSON,
    Index,
    Enum as SQLEnum,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum
from app.core.database import Base


class DocumentStatus(enum.Enum):
    PENDING = "PENDING"
    PROCESSING = "PROCESSING"
    READY = "READY"
    FAILED = "FAILED"


class SourceType(enum.Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    MD = "md"
    URL = "url"
    EMAIL = "email"
    AUDIO = "audio"
    VIDEO = "video"
    IMAGE = "image"
    NOTE = "note"


class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vault_id = Column(
        UUID(as_uuid=True),
        ForeignKey("vaults.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(500), index=True)
    filename = Column(String(500))
    source_type = Column(SQLEnum(SourceType), default=SourceType.PDF, index=True)
    source_url = Column(Text)
    file_path = Column(Text)
    raw_text = Column(Text)
    content_hash = Column(String(64), index=True)  # SHA-256 hash for duplicate detection
    language = Column(String(10), default="en")
    word_count = Column(Integer, default=0)
    status = Column(SQLEnum(DocumentStatus), default=DocumentStatus.PENDING, index=True)
    meta = Column("metadata", JSON, default=dict)  # NOTE: column named 'metadata' in DB
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vault = relationship("Vault", back_populates="documents")
    user = relationship("User", back_populates="documents")
    chunks = relationship(
        "Chunk", back_populates="document", cascade="all, delete-orphan", lazy="select"
    )
    document_tags = relationship(
        "DocumentTag", back_populates="document", cascade="all, delete-orphan"
    )
    annotations = relationship(
        "Annotation", back_populates="document", cascade="all, delete-orphan"
    )

    __table_args__ = (
        Index("idx_documents_vault_status", "vault_id", "status"),
        Index("idx_documents_user_created", "user_id", "created_at"),
    )
