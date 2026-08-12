from sqlalchemy import Column, String, Boolean, Text, DateTime, ForeignKey, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
from app.core.database import Base


class Vault(Base):
    __tablename__ = "vaults"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = Column(String(255), nullable=False)
    description = Column(Text)
    is_shared = Column(Boolean, default=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    # Relationships
    user = relationship("User", back_populates="vaults")
    documents = relationship(
        "Document", back_populates="vault", cascade="all, delete-orphan"
    )
    chunks = relationship("Chunk", back_populates="vault", cascade="all, delete-orphan")
    tags = relationship("Tag", back_populates="vault", cascade="all, delete-orphan")
    knowledge_edges = relationship(
        "KnowledgeEdge", back_populates="vault", cascade="all, delete-orphan"
    )
    chat_sessions = relationship(
        "ChatSession", back_populates="vault", cascade="all, delete-orphan"
    )
    members = relationship(
        "VaultMember", back_populates="vault", cascade="all, delete-orphan"
    )
    search_metrics = relationship(
        "SearchMetric", back_populates="vault", cascade="all, delete-orphan"
    )

    __table_args__ = (Index("idx_vaults_user_created", "user_id", "created_at"),)
