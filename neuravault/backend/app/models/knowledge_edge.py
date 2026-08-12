from sqlalchemy import Column, DateTime, ForeignKey, Float, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from app.core.database import Base

class KnowledgeEdge(Base):
    """
    Represents semantic connections between documents.
    Edges are created when document similarity exceeds threshold.
    """
    __tablename__ = "knowledge_edges"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vault_id = Column(UUID(as_uuid=True), ForeignKey("vaults.id", ondelete="CASCADE"), nullable=False, index=True)
    source_doc_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    target_doc_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    similarity = Column(Float, nullable=False)  # Cosine similarity score (0-1)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    vault = relationship("Vault", back_populates="knowledge_edges")
    source_doc = relationship("Document", foreign_keys=[source_doc_id])
    target_doc = relationship("Document", foreign_keys=[target_doc_id])

    __table_args__ = (
        UniqueConstraint('source_doc_id', 'target_doc_id', name='uq_edge_source_target'),
        Index('idx_edges_vault_similarity', 'vault_id', 'similarity'),
    )
