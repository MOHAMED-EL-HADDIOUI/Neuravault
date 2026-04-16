"""Tests for SQLAlchemy models and enums."""
import pytest
import uuid
from app.models import PlanType, DocumentStatus, SourceType


class TestEnumTypes:
    """Test database enum types."""

    def test_document_status_enum(self):
        """Test DocumentStatus enum values."""
        assert DocumentStatus.PENDING.value == "PENDING"
        assert DocumentStatus.PROCESSING.value == "PROCESSING"
        assert DocumentStatus.READY.value == "READY"
        assert DocumentStatus.FAILED.value == "FAILED"

    def test_source_type_enum(self):
        """Test SourceType enum values."""
        assert SourceType.PDF.value == "pdf"
        assert SourceType.DOCX.value == "docx"
        assert SourceType.TXT.value == "txt"
        assert SourceType.MD.value == "md"
        assert SourceType.URL.value == "url"
        assert SourceType.AUDIO.value == "audio"
        assert SourceType.VIDEO.value == "video"
        assert SourceType.IMAGE.value == "image"
        assert SourceType.NOTE.value == "note"
        assert SourceType.EMAIL.value == "email"

    def test_plan_type_enum(self):
        """Test PlanType enum values."""
        assert PlanType.FREE.value == "free"
        assert PlanType.PRO.value == "pro"
        assert PlanType.TEAM.value == "team"


class TestUserModel:
    """Test User model."""

    def test_user_model_import(self):
        from app.models import User

        assert hasattr(User, "__tablename__")
        assert User.__tablename__ == "users"

    def test_user_has_id_column(self):
        from app.models import User

        assert hasattr(User, "id")
        assert hasattr(User, "email")
        assert hasattr(User, "hashed_password")

    def test_user_has_plan_field(self):
        from app.models import User

        assert hasattr(User, "plan")


class TestVaultModel:
    """Test Vault model."""

    def test_vault_model_import(self):
        from app.models import Vault

        assert hasattr(Vault, "__tablename__")
        assert Vault.__tablename__ == "vaults"

    def test_vault_has_required_fields(self):
        from app.models import Vault

        assert hasattr(Vault, "id")
        assert hasattr(Vault, "name")
        assert hasattr(Vault, "user_id")


class TestDocumentModel:
    """Test Document model."""

    def test_document_model_import(self):
        from app.models import Document

        assert hasattr(Document, "__tablename__")
        assert Document.__tablename__ == "documents"

    def test_document_has_required_fields(self):
        from app.models import Document

        assert hasattr(Document, "id")
        assert hasattr(Document, "vault_id")
        assert hasattr(Document, "user_id")
        assert hasattr(Document, "title")
        assert hasattr(Document, "source_type")
        assert hasattr(Document, "status")

    def test_document_relationships(self):
        from app.models import Document

        assert hasattr(Document, "vault")
        assert hasattr(Document, "user")
        assert hasattr(Document, "chunks")


class TestChunkModel:
    """Test Chunk model."""

    def test_chunk_model_import(self):
        from app.models import Chunk

        assert hasattr(Chunk, "__tablename__")
        assert Chunk.__tablename__ == "chunks"

    def test_chunk_has_embedding_vector(self):
        from app.models import Chunk

        assert hasattr(Chunk, "embedding")
        assert hasattr(Chunk, "content")
        assert hasattr(Chunk, "chunk_index")


class TestKnowledgeEdgeModel:
    """Test KnowledgeEdge model."""

    def test_knowledge_edge_import(self):
        from app.models import KnowledgeEdge

        assert hasattr(KnowledgeEdge, "__tablename__")
        assert KnowledgeEdge.__tablename__ == "knowledge_edges"

    def test_knowledge_edge_fields(self):
        from app.models import KnowledgeEdge

        assert hasattr(KnowledgeEdge, "source_doc_id")
        assert hasattr(KnowledgeEdge, "target_doc_id")
        assert hasattr(KnowledgeEdge, "similarity")


class TestChatModels:
    """Test Chat session and message models."""

    def test_chat_session_import(self):
        from app.models.chat import ChatSession

        assert hasattr(ChatSession, "__tablename__")

    def test_chat_message_import(self):
        from app.models.chat import ChatMessage

        assert hasattr(ChatMessage, "__tablename__")
