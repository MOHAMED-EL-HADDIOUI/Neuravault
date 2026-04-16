"""Tests for semantic search service."""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.services.search import SearchService
from app.services.embedding import embedding_service
from app.models.document import DocumentStatus


class TestSearchService:
    """Test suite for SearchService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = MagicMock(spec=Session)
        return db

    @pytest.fixture
    def search_service(self, mock_db):
        """Create SearchService instance."""
        return SearchService(mock_db)

    def test_search_initializes_correctly(self, mock_db):
        """Test SearchService initialization."""
        service = SearchService(mock_db)
        assert service.db == mock_db

    @pytest.mark.asyncio
    async def test_search_returns_empty_for_no_results(self, search_service, mock_db):
        """Test search returns empty list when no results found."""
        mock_db.execute.return_value.fetchall.return_value = []

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            results = await search_service.search(
                query="test query",
                vault_id="00000000-0000-0000-0000-000000000001",
                top_k=10
            )

        assert results == []
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_filters_by_similarity(self, search_service, mock_db):
        """Test search filters results by similarity threshold."""
        mock_row = MagicMock()
        mock_row.chunk_id = "chunk-1"
        mock_row.document_id = "doc-1"
        mock_row.document_title = "Test Doc"
        mock_row.content = "Test content"
        mock_row.source_type = "pdf"
        mock_row.source_url = None
        mock_row.chunk_index = 0
        mock_row.similarity = 0.85

        mock_db.execute.return_value.fetchall.return_value = [mock_row]

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            results = await search_service.search(
                query="test",
                vault_id="00000000-0000-0000-0000-000000000001",
                top_k=10
            )

        assert len(results) == 1
        assert results[0]["document_title"] == "Test Doc"
        assert results[0]["similarity"] == 0.85

    @pytest.mark.asyncio
    async def test_search_with_filters(self, search_service, mock_db):
        """Test search with source_type filter."""
        mock_db.execute.return_value.fetchall.return_value = []

        filters = {"source_type": ["pdf", "note"]}

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            await search_service.search(
                query="test",
                vault_id="00000000-0000-0000-0000-000000000001",
                top_k=10,
                filters=filters
            )

        # Verify the query was executed with filters
        mock_db.execute.assert_called_once()

    @pytest.mark.asyncio
    async def test_search_with_date_range(self, search_service, mock_db):
        """Test search with date range filters."""
        mock_db.execute.return_value.fetchall.return_value = []

        filters = {
            "date_from": "2024-01-01",
            "date_to": "2024-12-31"
        }

        with patch.object(embedding_service, 'embed_query', return_value=[0.1] * 768):
            await search_service.search(
                query="test",
                vault_id="00000000-0000-0000-0000-000000000001",
                top_k=10,
                filters=filters
            )

        mock_db.execute.assert_called_once()

    def test_get_related_documents_empty_when_not_found(self, search_service, mock_db):
        """Test get_related_documents returns empty when document not found."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        results = search_service.get_related_documents(
            document_id="00000000-0000-0000-0000-000000000001",
            vault_id="00000000-0000-0000-0000-000000000001",
            top_k=5
        )

        assert results == []

    def test_get_related_documents_returns_formatted_results(self, search_service, mock_db):
        """Test get_related_documents returns properly formatted results."""
        # Mock source document
        mock_doc = MagicMock()
        mock_doc.id = "00000000-0000-0000-0000-000000000001"
        mock_doc.vault_id = "00000000-0000-0000-0000-000000000001"
        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        # Mock chunks
        mock_chunk = MagicMock()
        mock_chunk.embedding = [0.1] * 768
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_chunk]

        # Mock SQL result
        mock_row = MagicMock()
        mock_row.document_id = "doc-2"
        mock_row.title = "Related Doc"
        mock_row.source_type = "pdf"
        mock_row.created_at = None
        mock_row.similarity = 0.85

        mock_db.execute.return_value.fetchall.return_value = [mock_row]

        results = search_service.get_related_documents(
            document_id="00000000-0000-0000-0000-000000000001",
            vault_id="00000000-0000-0000-0000-000000000001",
            top_k=5
        )

        assert len(results) == 1
        assert results[0]["document_id"] == "doc-2"
        assert results[0]["title"] == "Related Doc"
        assert results[0]["similarity"] == 0.85

    def test_get_related_documents_filters_by_threshold(self, search_service, mock_db):
        """Test get_related_documents filters by similarity threshold."""
        mock_doc = MagicMock()
        mock_db.query.return_value.filter.return_value.first.return_value = mock_doc

        mock_chunk = MagicMock()
        mock_chunk.embedding = [0.1] * 768
        mock_db.query.return_value.filter.return_value.all.return_value = [mock_chunk]

        # Mock result below threshold
        mock_row = MagicMock()
        mock_row.document_id = "doc-2"
        mock_row.title = "Related Doc"
        mock_row.source_type = "pdf"
        mock_row.created_at = None
        mock_row.similarity = 0.5  # Below default 0.7 threshold

        mock_db.execute.return_value.fetchall.return_value = [mock_row]

        results = search_service.get_related_documents(
            document_id="00000000-0000-0000-0000-000000000001",
            vault_id="00000000-0000-0000-0000-000000000001",
            top_k=5
        )

        # Should be empty due to threshold
        assert results == []
