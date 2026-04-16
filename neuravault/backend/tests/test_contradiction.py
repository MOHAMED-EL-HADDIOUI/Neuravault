"""Tests for contradiction detection service."""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
import numpy as np

from app.services.contradiction import ContradictionService


class TestContradictionService:
    """Test suite for ContradictionService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = MagicMock(spec=Session)
        return db

    @pytest.fixture
    def contradiction_service(self, mock_db):
        """Create ContradictionService instance."""
        return ContradictionService(mock_db)

    def test_service_initialization(self, contradiction_service):
        """Test service initialization."""
        assert contradiction_service.similarity_threshold == 0.85
        assert contradiction_service.contradiction_threshold == 0.7

    def test_find_contradictions_empty_when_no_docs(self, contradiction_service, mock_db):
        """Test find_contradictions returns empty for vault with no documents."""
        mock_db.query.return_value.filter.return_value.all.return_value = []

        import asyncio
        result = asyncio.run(contradiction_service.find_contradictions("vault-1"))

        assert result == []

    def test_find_contradictions_single_document(self, contradiction_service, mock_db):
        """Test find_contradictions returns empty for single document."""
        mock_doc = MagicMock()
        mock_doc.id = "doc-1"
        mock_doc.vault_id = "vault-1"
        mock_doc.status = "ready"

        mock_db.query.return_value.filter.return_value.all.return_value = [mock_doc]

        import asyncio
        result = asyncio.run(contradiction_service.find_contradictions("vault-1"))

        assert result == []

    def test_cosine_similarity_correct(self, contradiction_service):
        """Test cosine similarity calculation."""
        vec1 = np.array([1.0, 0.0, 0.0])
        vec2 = np.array([1.0, 0.0, 0.0])

        similarity = contradiction_service._cosine_similarity(vec1, vec2)

        assert abs(similarity - 1.0) < 0.0001

    def test_cosine_similarity_orthogonal(self, contradiction_service):
        """Test cosine similarity for orthogonal vectors."""
        vec1 = np.array([1.0, 0.0, 0.0])
        vec2 = np.array([0.0, 1.0, 0.0])

        similarity = contradiction_service._cosine_similarity(vec1, vec2)

        assert abs(similarity) < 0.0001

    def test_analyze_temporal_conflict_same_period(self, contradiction_service):
        """Test temporal conflict detection for same period."""
        mock_doc1 = MagicMock()
        mock_doc1.raw_text = "This happened in 2020 and 2021."
        mock_doc2 = MagicMock()
        mock_doc2.raw_text = "This occurred in 2020."

        score = contradiction_service._analyze_temporal_conflict(mock_doc1, mock_doc2)

        # Should not flag as conflicting since they share years
        assert score < 0.8

    def test_analyze_temporal_conflict_different_periods(self, contradiction_service):
        """Test temporal conflict for different periods."""
        mock_doc1 = MagicMock()
        mock_doc1.raw_text = "This happened in 1990."
        mock_doc2 = MagicMock()
        mock_doc2.raw_text = "This occurred in 2020."

        score = contradiction_service._analyze_temporal_conflict(mock_doc1, mock_doc2)

        # Should detect potential conflict
        assert score > 0

    def test_get_preview_short_text(self, contradiction_service):
        """Test preview generation for short text."""
        text = "Short text."
        preview = contradiction_service._get_preview(text, 200)

        assert preview == "Short text."

    def test_get_preview_long_text(self, contradiction_service):
        """Test preview generation for long text."""
        text = "This is a longer piece of text that should be truncated."
        preview = contradiction_service._get_preview(text, 30)

        assert len(preview) <= 33  # 30 + "..."
        assert preview.endswith("...") or len(preview) < 30

    def test_generate_contradiction_explanation(self, contradiction_service, mock_db):
        """Test contradiction explanation generation."""
        mock_doc1 = MagicMock()
        mock_doc1.raw_text = "Text from doc 1"
        mock_doc2 = MagicMock()
        mock_doc2.raw_text = "Text from doc 2"

        mock_chunk1 = MagicMock()
        mock_chunk1.content = "Content 1"
        mock_chunk2 = MagicMock()
        mock_chunk2.content = "Content 2"

        explanation = contradiction_service._generate_contradiction_explanation(
            mock_doc1, mock_doc2, [mock_chunk1], [mock_chunk2]
        )

        assert isinstance(explanation, str)
        assert len(explanation) > 0

    @pytest.mark.asyncio
    async def test_check_document_for_contradictions(self, contradiction_service, mock_db):
        """Test checking a single document for contradictions."""
        mock_db.query.return_value.filter.return_value.first.return_value = None

        result = await contradiction_service.check_document_for_contradictions(
            document_id="doc-1", vault_id="vault-1"
        )

        assert isinstance(result, list)
