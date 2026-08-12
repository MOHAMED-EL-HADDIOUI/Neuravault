from sqlalchemy import (
    Column,
    String,
    DateTime,
    ForeignKey,
    JSON,
    UniqueConstraint,
    Float,
    Boolean,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
import uuid
from datetime import datetime
from app.core.database import Base


class Tag(Base):
    __tablename__ = "tags"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vault_id = Column(
        UUID(as_uuid=True),
        ForeignKey("vaults.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(255), nullable=False, index=True)
    embedding = Column(Vector(768), nullable=True)  # For semantic tag matching
    color = Column(String(7), default="#3B82F6")  # Hex color
    is_auto = Column(Boolean, default=False, index=True)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    vault = relationship("Vault", back_populates="tags")
    document_tags = relationship(
        "DocumentTag", back_populates="tag", cascade="all, delete-orphan"
    )

    __table_args__ = (UniqueConstraint("vault_id", "name", name="uq_tag_vault_name"),)


class DocumentTag(Base):
    """Many-to-many association table between documents and tags with confidence score."""

    __tablename__ = "document_tags"

    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    tag_id = Column(
        UUID(as_uuid=True),
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )
    confidence = Column(Float, default=1.0)  # Confidence score for auto-generated tags
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    document = relationship("Document", back_populates="document_tags")
    tag = relationship("Tag", back_populates="document_tags")
