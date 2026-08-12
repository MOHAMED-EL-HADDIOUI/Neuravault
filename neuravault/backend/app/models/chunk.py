from sqlalchemy import Column, Text, Integer, DateTime, ForeignKey, JSON, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector
import uuid
from datetime import datetime
from app.core.database import Base


class Chunk(Base):
    __tablename__ = "chunks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(
        UUID(as_uuid=True),
        ForeignKey("documents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    vault_id = Column(
        UUID(as_uuid=True),
        ForeignKey("vaults.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content = Column(Text, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    token_count = Column(Integer, default=0)
    embedding = Column(Vector(768), nullable=True)  # pgvector 768-dim, index created via migration
    meta = Column(
        "metadata", JSON, default=dict
    )  # NOTE: column named 'metadata' in DB, page_num, timestamp, sentence_count, etc.
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    document = relationship("Document", back_populates="chunks")
    vault = relationship("Vault", back_populates="chunks")
    annotations = relationship(
        "Annotation", back_populates="chunk", cascade="all, delete-orphan"
    )

    # IVFFlat index for cosine similarity search (created via SQL migration)
    __table_args__ = (
        Index("idx_chunks_vault_created", "vault_id", "created_at"),
        Index("idx_chunks_vault_document", "vault_id", "document_id"),
    )
