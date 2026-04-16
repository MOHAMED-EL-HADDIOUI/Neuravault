# Import all models to register them with SQLAlchemy Base
from .user import User, PlanType, UserRole
from .vault import Vault
from .document import Document, DocumentStatus, SourceType
from .chunk import Chunk
from .tag import Tag, DocumentTag
from .knowledge_edge import KnowledgeEdge
from .chat import ChatSession, ChatMessage
from .annotation import Annotation, AnnotationReaction
from .vault_member import VaultMember, VaultShareInvite, MemberRole

__all__ = [
    "User",
    "PlanType",
    "UserRole",
    "Vault",
    "Document",
    "DocumentStatus",
    "SourceType",
    "Chunk",
    "Tag",
    "DocumentTag",
    "KnowledgeEdge",
    "ChatSession",
    "ChatMessage",
    "Annotation",
    "AnnotationReaction",
    "VaultMember",
    "VaultShareInvite",
    "MemberRole",
]
