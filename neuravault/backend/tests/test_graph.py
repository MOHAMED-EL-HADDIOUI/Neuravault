"""Tests for knowledge graph service."""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session

from app.services.graph import GraphService


class TestGraphService:
    """Test suite for GraphService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = MagicMock(spec=Session)
        return db

    @pytest.fixture
    def graph_service(self, mock_db):
        """Create GraphService instance."""
        return GraphService(mock_db)

    def test_service_initialization(self, graph_service, mock_db):
        """Test GraphService initialization."""
        assert graph_service.db == mock_db

    def test_get_document_embeddings_empty(self, graph_service, mock_db):
        """Test get_document_embeddings returns empty dict for empty vault."""
        mock_db.execute.return_value.fetchall.return_value = []

        result = graph_service.get_document_embeddings(
            vault_id="00000000-0000-0000-0000-000000000001"
        )

        assert result == {}
        assert isinstance(result, dict)

    def test_get_document_embeddings_returns_dict(self, graph_service, mock_db):
        """Test get_document_embeddings returns dict of embeddings."""
        mock_doc_id = MagicMock()
        mock_doc_id.id = "doc-1"
        mock_doc_id.mean_embedding = [0.1] * 768

        mock_db.execute.return_value.fetchall.return_value = [mock_doc_id]

        result = graph_service.get_document_embeddings(
            vault_id="00000000-0000-0000-0000-000000000001"
        )

        assert "doc-1" in result
        assert len(result["doc-1"]) == 768

    def test_build_graph_empty_vault(self, graph_service, mock_db):
        """Test build_graph returns empty list for empty vault."""
        with patch.object(graph_service, 'get_document_embeddings', return_value={}):
            result = graph_service.build_graph(
                vault_id="00000000-0000-0000-0000-000000000001",
                threshold=0.75
            )

        assert result == []

    def test_build_graph_single_document(self, graph_service, mock_db):
        """Test build_graph with single document (no edges possible)."""
        embeddings = {"doc-1": [0.1] * 768}

        with patch.object(graph_service, 'get_document_embeddings', return_value=embeddings):
            result = graph_service.build_graph(
                vault_id="00000000-0000-0000-0000-000000000001",
                threshold=0.75
            )

        # Single document means no pairs, hence empty edges
        assert result == []

    def test_build_graph_two_documents(self, graph_service, mock_db):
        """Test build_graph creates edge between two similar documents."""
        # Mock embeddings that will produce high similarity
        embeddings = {
            "doc-1": [1.0] + [0.0] * 767,  # Identical vectors = similarity 1.0
            "doc-2": [1.0] + [0.0] * 767,
        }

        with patch.object(graph_service, 'get_document_embeddings', return_value=embeddings):
            with patch.object(graph_service.db, 'merge'):
                with patch.object(graph_service.db, 'commit'):
                    result = graph_service.build_graph(
                        vault_id="00000000-0000-0000-0000-000000000001",
                        threshold=0.5  # Lower threshold
                    )

        # Should create one edge between doc-1 and doc-2
        assert len(result) == 1

    def test_build_graph_filters_by_threshold(self, graph_service, mock_db):
        """Test build_graph only creates edges above threshold."""
        # Create documents with varying similarity
        embeddings = {
            "doc-1": [1.0] + [0.0] * 767,  # Identical
            "doc-2": [1.0] + [0.0] * 767,
            "doc-3": [0.0] + [1.0] * 767,  # Orthogonal
        }

        with patch.object(graph_service, 'get_document_embeddings', return_value=embeddings):
            with patch.object(graph_service.db, 'merge'):
                with patch.object(graph_service.db, 'commit'):
                    result = graph_service.build_graph(
                        vault_id="00000000-0000-0000-0000-000000000001",
                        threshold=0.9  # High threshold
                    )

        # Should only include high-similarity edges
        for edge in result:
            assert edge["similarity"] >= 0.9

    def test_get_graph_data_structure(self, graph_service, mock_db):
        """Test get_graph_data returns correct structure."""
        mock_doc = MagicMock()
        mock_doc.id = "doc-1"
        mock_doc.title = "Test Document"
        mock_doc.source_type = "pdf"
        mock_doc.created_at = MagicMock()
        mock_doc.created_at.isoformat.return_value = "2024-01-01T00:00:00"

        mock_db.query.return_value.filter.return_value.all.return_value = [mock_doc]
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = graph_service.get_graph_data(
            vault_id="00000000-0000-0000-0000-000000000001"
        )

        assert "nodes" in result
        assert "links" in result
        assert "vault_id" in result
        assert isinstance(result["nodes"], list)
        assert isinstance(result["links"], list)

    def test_get_graph_data_includes_nodes_and_links(self, graph_service, mock_db):
        """Test get_graph_data includes node and link information."""
        mock_doc = MagicMock()
        mock_doc.id = "doc-1"
        mock_doc.title = "Test Doc"
        mock_doc.source_type = "pdf"
        mock_doc.created_at = None

        mock_edge = MagicMock()
        mock_edge.source_doc_id = "doc-1"
        mock_edge.target_doc_id = "doc-2"
        mock_edge.similarity = 0.85

        mock_db.query.return_value.filter.return_value.all.side_effect = [
            [mock_doc],  # Documents
            [mock_edge]  # Edges
        ]

        result = graph_service.get_graph_data(
            vault_id="00000000-0000-0000-0000-000000000001"
        )

        assert len(result["nodes"]) == 1
        assert len(result["links"]) == 1
        assert result["nodes"][0]["title"] == "Test Doc"

    def test_get_clusters_empty(self, graph_service, mock_db):
        """Test get_clusters returns empty for empty vault."""
        with patch.object(graph_service, 'get_document_embeddings', return_value={}):
            result = graph_service.get_clusters(
                vault_id="00000000-0000-0000-0000-000000000001"
            )

        assert result == []
