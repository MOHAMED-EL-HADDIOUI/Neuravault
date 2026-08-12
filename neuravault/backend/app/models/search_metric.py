"""
Search metrics model for tracking search quality.
"""
from sqlalchemy import Column, String, Integer, Float, DateTime, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

from app.core.database import Base


class SearchMetric(Base):
    """
    Track search quality metrics for analysis and improvement.

    Metrics tracked:
    - User clicks on results (implicit relevance)
    - Dwell time on documents (time spent reading)
    - Result position when clicked
    - Query characteristics
    """
    __tablename__ = "search_metrics"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    vault_id = Column(UUID(as_uuid=True), ForeignKey("vaults.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)

    # Query information
    query = Column(String(500), nullable=False)
    query_length = Column(Integer, nullable=False)  # Number of words

    # Results information
    total_results = Column(Integer, nullable=False)
    top_k = Column(Integer, nullable=False)  # Number of results requested

    # User interaction
    clicked_document_id = Column(UUID(as_uuid=True), ForeignKey("documents.id", ondelete="SET NULL"), nullable=True)
    clicked_position = Column(Integer, nullable=True)  # Position in results (0-indexed)
    clicked_score = Column(Float, nullable=True)  # Similarity score of clicked result
    dwell_time_seconds = Column(Integer, nullable=True)  # Time spent on document

    # Quality indicators
    had_click = Column(Integer, default=0)  # 1 if user clicked any result, 0 otherwise
    clicked_in_top_3 = Column(Integer, default=0)  # 1 if clicked result was in top 3
    clicked_in_top_5 = Column(Integer, default=0)  # 1 if clicked result was in top 5

    # Additional metadata
    meta = Column(JSON, nullable=True)  # Store additional context

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    vault = relationship("Vault", back_populates="search_metrics")
    user = relationship("User")
    document = relationship("Document")
