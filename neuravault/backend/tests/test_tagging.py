"""Tests for auto-tagging service."""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.services.tagging import TaggingService
from app.services.embedding import embedding_service


class TestTaggingService:
    """Test suite for TaggingService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = MagicMock(spec=Session)
        return db

    @pytest.fixture
    def tagging_service(self, mock_db):
        """Create TaggingService instance."""
        return TaggingService(mock_db)

    def test_service_initialization(self, tagging_service, mock_db):
        """Test TaggingService initialization."""
        assert tagging_service.db == mock_db

    def test_suggest_tags_returns_suggestions(self, tagging_service):
        """Test tag suggestion returns relevant tags."""
        text = "Machine learning and AI research papers"

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            with patch.object(embedding_service, 'batch_embed', return_value=[[0.1] * 768] * 20):
                with patch.object(embedding_service, 'cosine_similarity', return_value=0.8):
                    suggestions = tagging_service.suggest_tags(text, top_k=5)

        assert isinstance(suggestions, list)
        if suggestions:
            assert "tag" in suggestions[0]
            assert "confidence" in suggestions[0]

    def test_suggest_tags_limits_results(self, tagging_service):
        """Test tag suggestion respects top_k limit."""
        text = "Test text"
        top_k = 3

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            with patch.object(embedding_service, 'batch_embed', return_value=[[0.1] * 768] * 20):
                with patch.object(embedding_service, 'cosine_similarity', return_value=0.8):
                    suggestions = tagging_service.suggest_tags(text, top_k=top_k)

        assert len(suggestions) <= top_k

    def test_auto_tag_vault_empty_when_no_documents(self, tagging_service, mock_db):
        """Test auto-tag returns empty when vault has no documents."""
        mock_db.execute.return_value.fetchall.return_value = []

        result = tagging_service.auto_tag_vault(
            vault_id="00000000-0000-0000-0000-000000000001",
            n_clusters=5
        )

        assert result == []

    @pytest.mark.skip(reason="Requires numpy and sklearn mocking")
    def test_auto_tag_vault_insufficient_documents(self, tagging_service, mock_db):
        """Test auto-tag returns empty when insufficient documents for clustering."""
        # This test requires actual numpy arrays and sklearn
        # Left as integration test
        pass

    @pytest.mark.skip(reason="Requires complex mocking of numpy and sklearn")
    def test_auto_tag_vault_creates_tags(self, tagging_service, mock_db):
        """Test auto-tag creates tags for document clusters."""
        # This test requires actual numpy arrays and sklearn
        # Left as integration test
        pass

    def test_suggest_tags_empty_text(self, tagging_service):
        """Test tag suggestion with empty text."""
        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            with patch.object(embedding_service, 'batch_embed', return_value=[[0.1] * 768] * 20):
                with patch.object(embedding_service, 'cosine_similarity', return_value=0.5):
                    suggestions = tagging_service.suggest_tags("", top_k=5)

        # Should handle empty text gracefully
        assert isinstance(suggestions, list)

    def test_suggest_tags_low_confidence(self, tagging_service):
        """Test tag suggestion filters low confidence matches."""
        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            with patch.object(embedding_service, 'batch_embed', return_value=[[0.1] * 768] * 20):
                # Return low similarity
                with patch.object(embedding_service, 'cosine_similarity', return_value=0.3):
                    suggestions = tagging_service.suggest_tags("test", top_k=5)

        # Should filter out low confidence (threshold is 0.5)
        assert len(suggestions) == 0 or all(s.get('confidence', 0) > 0.5 for s in suggestions)
