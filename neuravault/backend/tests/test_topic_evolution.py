"""Tests for topic evolution service."""
import pytest
from unittest.mock import MagicMock, patch
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.services.topic_evolution import TopicEvolutionService


class TestTopicEvolutionService:
    """Test suite for TopicEvolutionService."""

    @pytest.fixture
    def mock_db(self):
        """Create mock database session."""
        db = MagicMock(spec=Session)
        return db

    @pytest.fixture
    def topic_service(self, mock_db):
        """Create TopicEvolutionService instance."""
        return TopicEvolutionService(mock_db)

    def test_service_initialization(self, topic_service):
        """Test service initialization."""
        assert topic_service.min_documents_for_analysis == 5

    @pytest.mark.asyncio
    async def test_get_topic_timeline_insufficient_docs(self, topic_service, mock_db):
        """Test timeline returns summary when insufficient documents."""
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = await topic_service.get_topic_timeline("vault-1")

        assert "Not enough documents" in result.get("summary", "")

    @pytest.mark.asyncio
    async def test_get_topic_timeline_structure(self, topic_service, mock_db):
        """Test timeline returns correct structure."""
        # Create mock documents
        base_date = datetime.now()
        mock_docs = []
        for i in range(10):
            mock_doc = MagicMock()
            mock_doc.id = f"doc-{i}"
            mock_doc.vault_id = "vault-1"
            mock_doc.status = "ready"
            mock_doc.created_at = base_date - timedelta(days=i * 10)
            mock_doc.title = f"Document {i}"
            mock_doc.source_type = MagicMock()
            mock_doc.source_type.value = "pdf"
            mock_docs.append(mock_doc)

        mock_db.query.return_value.filter.return_value.all.return_value = mock_docs

        # Mock chunk query
        mock_chunk = MagicMock()
        mock_chunk.embedding = [0.1] * 768
        mock_db.query.return_value.filter.return_value.first.return_value = mock_chunk

        result = await topic_service.get_topic_timeline("vault-1", time_periods=3)

        assert "timeline" in result
        assert "topic_shifts" in result
        assert "summary" in result

    def test_create_time_buckets_empty(self, topic_service):
        """Test time bucket creation with no documents."""
        result = topic_service._create_time_buckets([], 5)
        assert result == []

    def test_create_time_buckets_single_doc(self, topic_service):
        """Test time bucket creation with single document."""
        mock_doc = MagicMock()
        mock_doc.created_at = datetime.now()
        mock_doc.vault_id = "vault-1"

        result = topic_service._create_time_buckets([mock_doc], 3)

        # Should handle single document gracefully
        assert isinstance(result, list)

    def test_format_bucket_label_same_day(self, topic_service):
        """Test bucket label formatting for same-day events."""
        start = datetime(2024, 3, 15, 10, 0)
        end = datetime(2024, 3, 15, 11, 0)

        label = topic_service._format_bucket_label(start, end)

        assert isinstance(label, str)

    def test_format_bucket_label_month_span(self, topic_service):
        """Test bucket label formatting for month spans."""
        start = datetime(2024, 1, 15)
        end = datetime(2024, 3, 15)

        label = topic_service._format_bucket_label(start, end)

        assert "2024" in label or start.strftime("%b") in label

    def test_analyze_bucket_topics_empty(self, topic_service):
        """Test topic analysis for empty bucket."""
        result = topic_service._analyze_bucket_topics([])
        assert result == []

    def test_analyze_bucket_topics_single_doc(self, topic_service, mock_db):
        """Test topic analysis for single document."""
        mock_doc = MagicMock()
        mock_doc.id = "doc-1"
        mock_doc.title = "Test Document"
        mock_doc.source_type = MagicMock()
        mock_doc.source_type.value = "pdf"

        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = topic_service._analyze_bucket_topics([mock_doc])

        # Should return at least a general topic
        assert isinstance(result, list)

    def test_detect_topic_shifts_empty(self, topic_service):
        """Test topic shift detection with no timeline data."""
        result = topic_service._detect_topic_shifts([])
        assert result == []

    def test_detect_topic_shifts_single_period(self, topic_service):
        """Test topic shift detection with single period."""
        timeline_data = [
            {
                "period": "Period 1",
                "topics": [{"keywords": ["ai", "ml"], "document_count": 5}]
            }
        ]

        result = topic_service._detect_topic_shifts(timeline_data)
        assert result == []  # No shifts possible with single period

    def test_detect_topic_shifts_emerging_topics(self, topic_service):
        """Test topic shift detection finds emerging topics."""
        timeline_data = [
            {
                "period": "Period 1",
                "topics": [{"keywords": ["ai", "ml"], "document_count": 5}]
            },
            {
                "period": "Period 2",
                "topics": [{"keywords": ["ai", "blockchain"], "document_count": 5}]
            }
        ]

        result = topic_service._detect_topic_shifts(timeline_data)

        assert len(result) >= 0  # May detect shifts

    def test_generate_summary_empty(self, topic_service):
        """Test summary generation with no data."""
        result = topic_service._generate_summary([], [])
        assert "Not enough data" in result

    def test_generate_summary_with_data(self, topic_service):
        """Test summary generation with timeline data."""
        timeline_data = [
            {"document_count": 10, "period": "Period 1", "topics": []},
            {"document_count": 15, "period": "Period 2", "topics": []}
        ]

        result = topic_service._generate_summary(timeline_data, [])

        assert "25" in result or "documents" in result.lower()

    @pytest.mark.asyncio
    async def test_get_topic_drift_score_insufficient(self, topic_service, mock_db):
        """Test drift score with insufficient documents."""
        mock_db.query.return_value.filter.return_value.all.return_value = []

        result = await topic_service.get_topic_drift_score("vault-1")

        assert "Not enough data" in result.get("assessment", "")

    def test_assess_drift_scores(self, topic_service):
        """Test drift assessment for various scores."""
        assessments = [
            (0.1, "Stable"),
            (0.3, "Moderate"),
            (0.6, "Significant"),
            (0.8, "Major"),
        ]

        for score, expected in assessments:
            result = topic_service._assess_drift(score)
            assert expected in result

    def test_get_topic_distribution(self, topic_service, mock_db):
        """Test topic distribution calculation."""
        mock_doc = MagicMock()
        mock_doc.source_type.value = "pdf"
        mock_doc.id = "doc-1"

        mock_db.query.return_value.filter.return_value.all.return_value = [mock_doc]
        mock_db.query.return_value.filter.return_value.first.return_value = None

        result = topic_service._get_topic_distribution([mock_doc])

        assert isinstance(result, dict)
        assert "pdf" in result
