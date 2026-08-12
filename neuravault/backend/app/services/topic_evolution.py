from typing import List, Dict, Any, Optional
import numpy as np
from datetime import datetime, timedelta
from collections import defaultdict
from sqlalchemy.orm import Session
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.models.tag import Tag, DocumentTag
from .embedding import embedding_service


class TopicEvolutionService:
    """
    Tracks how topics evolve over time in a vault.
    Analyzes document clusters to detect shifts in focus areas.
    """

    def __init__(self, db: Session):
        self.db = db
        self.min_documents_for_analysis = 5

    async def get_topic_timeline(
        self, vault_id: str, time_periods: int = 6
    ) -> Dict[str, Any]:
        """
        Generate a timeline showing how topics evolve over time.
        Groups documents by time periods and identifies dominant topics.
        """
        documents = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id,
                Document.status == DocumentStatus.READY,
                Document.created_at.isnot(None),
            )
            .order_by(Document.created_at)
            .all()
        )

        if len(documents) < self.min_documents_for_analysis:
            return {
                "timeline": [],
                "topic_shifts": [],
                "summary": "Not enough documents for topic evolution analysis",
            }

        # Split into time periods
        time_buckets = self._create_time_buckets(documents, time_periods)

        # Analyze topics per bucket
        timeline_data = []
        for bucket in time_buckets:
            bucket_topics = self._analyze_bucket_topics(bucket["documents"])
            timeline_data.append(
                {
                    "period": bucket["label"],
                    "start_date": bucket["start"].isoformat(),
                    "end_date": bucket["end"].isoformat(),
                    "document_count": len(bucket["documents"]),
                    "topics": bucket_topics,
                }
            )

        # Detect topic shifts
        topic_shifts = self._detect_topic_shifts(timeline_data)

        return {
            "timeline": timeline_data,
            "topic_shifts": topic_shifts,
            "summary": self._generate_summary(timeline_data, topic_shifts),
        }

    def _create_time_buckets(
        self, documents: List[Document], num_buckets: int
    ) -> List[Dict[str, Any]]:
        """Split documents into time buckets."""
        if not documents:
            return []

        dates = [d.created_at for d in documents if d.created_at]
        if not dates:
            return []

        min_date = min(dates)
        max_date = max(dates)

        # Calculate bucket size
        total_days = (max_date - min_date).days or 1
        bucket_days = max(1, total_days // num_buckets)

        buckets = []
        current_date = min_date

        for i in range(num_buckets):
            bucket_start = current_date
            bucket_end = current_date + timedelta(days=bucket_days)

            # Include documents in this bucket
            bucket_docs = [
                d
                for d in documents
                if d.created_at and bucket_start <= d.created_at < bucket_end
            ]

            if bucket_docs:
                buckets.append(
                    {
                        "label": self._format_bucket_label(bucket_start, bucket_end),
                        "start": bucket_start,
                        "end": bucket_end,
                        "documents": bucket_docs,
                    }
                )

            current_date = bucket_end

        return buckets

    def _format_bucket_label(self, start: datetime, end: datetime) -> str:
        """Format bucket label for display."""
        if (end - start).days <= 1:
            return start.strftime("%b %d")
        elif (end - start).days <= 31:
            return start.strftime("%b %d")
        else:
            return start.strftime("%b %Y")

    def _analyze_bucket_topics(self, documents: List[Document]) -> List[Dict[str, Any]]:
        """Analyze the main topics in a time bucket."""
        if not documents:
            return []

        # Get embeddings for all documents
        embeddings = []
        doc_data = []

        for doc in documents:
            chunks = self.db.query(Chunk).filter(Chunk.document_id == doc.id).all()

            if chunks and chunks[0].embedding:
                emb = np.mean([c.embedding for c in chunks], axis=0)
                embeddings.append(emb)
                doc_data.append(
                    {
                        "id": str(doc.id),
                        "title": doc.title,
                        "source_type": doc.source_type.value
                        if doc.source_type
                        else "unknown",
                    }
                )

        if len(embeddings) < 2:
            return [
                {"topic": "General", "keywords": [], "document_count": len(documents)}
            ]

        # Cluster documents by topic
        embeddings_array = np.array(embeddings)
        n_clusters = min(3, len(embeddings))

        kmeans = KMeans(n_clusters=n_clusters, random_state=42, n_init=10)
        labels = kmeans.fit_predict(embeddings_array)

        topics = []
        for i in range(n_clusters):
            cluster_indices = [j for j, label in enumerate(labels) if label == i]
            cluster_docs = [doc_data[j] for j in cluster_indices]

            # Get keywords from cluster
            keywords = self._extract_keywords_from_cluster(cluster_docs, documents)

            topics.append(
                {
                    "topic_id": i,
                    "topic": f"Topic {i + 1}",
                    "keywords": keywords[:5],
                    "document_count": len(cluster_docs),
                    "documents": cluster_docs[:3],  # Top 3 representative docs
                }
            )

        return topics

    def _extract_keywords_from_cluster(
        self, cluster_docs: List[Dict], all_documents: List[Document]
    ) -> List[str]:
        """Extract representative keywords from a cluster."""
        from collections import Counter
        import re

        # Get document titles and combine
        text = " ".join([d.get("title", "") or "" for d in cluster_docs])

        # Simple keyword extraction
        words = re.findall(r"\b[a-z]{4,}\b", text.lower())

        # Common stopwords to exclude
        stopwords = {
            "this",
            "that",
            "with",
            "from",
            "have",
            "been",
            "will",
            "what",
            "when",
            "where",
        }
        words = [w for w in words if w not in stopwords]

        # Get most common
        word_counts = Counter(words)
        return [word for word, count in word_counts.most_common(5)]

    def _detect_topic_shifts(self, timeline_data: List[Dict]) -> List[Dict[str, Any]]:
        """Detect significant topic shifts between time periods."""
        shifts = []

        for i in range(1, len(timeline_data)):
            prev_topics = timeline_data[i - 1]["topics"]
            curr_topics = timeline_data[i]["topics"]

            # Check for new topics
            prev_keywords = set()
            for topic in prev_topics:
                prev_keywords.update(topic.get("keywords", []))

            new_keywords = set()
            for topic in curr_topics:
                new_keywords.update(topic.get("keywords", []))

            emerging = new_keywords - prev_keywords
            declining = prev_keywords - new_keywords

            if emerging or declining:
                shifts.append(
                    {
                        "from_period": timeline_data[i - 1]["period"],
                        "to_period": timeline_data[i]["period"],
                        "emerging_topics": list(emerging)[:5],
                        "declining_topics": list(declining)[:5],
                        "significance": len(emerging) + len(declining),
                    }
                )

        return shifts

    def _generate_summary(
        self, timeline_data: List[Dict], topic_shifts: List[Dict]
    ) -> str:
        """Generate a natural language summary of topic evolution."""
        if not timeline_data:
            return "Not enough data for analysis."

        total_docs = sum(b["document_count"] for b in timeline_data)
        periods = len(timeline_data)

        summary_parts = [
            f"Analyzed {total_docs} documents across {periods} time periods."
        ]

        if topic_shifts:
            major_shifts = [s for s in topic_shifts if s["significance"] > 3]
            if major_shifts:
                latest_shift = major_shifts[-1]
                summary_parts.append(
                    f"Major shift detected from {latest_shift['from_period']} to {latest_shift['to_period']} "
                    f"with new topics emerging: {', '.join(latest_shift['emerging_topics'][:3])}"
                )

        return " ".join(summary_parts)

    async def get_topic_drift_score(self, vault_id: str) -> Dict[str, Any]:
        """
        Calculate how much the topic focus has drifted over time.
        Returns a score from 0 (stable) to 1 (completely shifted).
        """
        documents = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id, Document.status == DocumentStatus.READY
            )
            .order_by(Document.created_at)
            .all()
        )

        if len(documents) < 10:
            return {"drift_score": 0.0, "assessment": "Not enough data"}

        # Split into early and late documents
        mid = len(documents) // 2
        early_docs = documents[:mid]
        late_docs = documents[mid:]

        # Get topic distributions
        early_topics = self._get_topic_distribution(early_docs)
        late_topics = self._get_topic_distribution(late_docs)

        # Calculate drift using cosine similarity
        all_topics = set(early_topics.keys()) | set(late_topics.keys())

        early_vec = [early_topics.get(t, 0) for t in sorted(all_topics)]
        late_vec = [late_topics.get(t, 0) for t in sorted(all_topics)]

        early_arr = np.array(early_vec)
        late_arr = np.array(late_vec)

        # Normalize
        early_norm = early_arr / (np.linalg.norm(early_arr) + 1e-10)
        late_norm = late_arr / (np.linalg.norm(late_arr) + 1e-10)

        # Cosine similarity
        similarity = np.dot(early_norm, late_norm)
        drift_score = 1 - similarity

        assessment = self._assess_drift(drift_score)

        return {
            "drift_score": float(drift_score),
            "assessment": assessment,
            "early_topics": early_topics,
            "late_topics": late_topics,
        }

    def _get_topic_distribution(self, documents: List[Document]) -> Dict[str, float]:
        """Get topic distribution based on source types and tags."""
        distribution = defaultdict(int)

        for doc in documents:
            if doc.source_type:
                source = (
                    doc.source_type.value
                    if hasattr(doc.source_type, "value")
                    else str(doc.source_type)
                )
                distribution[source] += 1

            # Count tags
            doc_tags = (
                self.db.query(DocumentTag)
                .filter(DocumentTag.document_id == doc.id)
                .all()
            )
            for dt in doc_tags:
                tag = self.db.query(Tag).filter(Tag.id == dt.tag_id).first()
                if tag:
                    distribution[tag.name] += 1

        # Normalize to proportions
        total = sum(distribution.values()) or 1
        return {k: v / total for k, v in distribution.items()}

    def _assess_drift(self, drift_score: float) -> str:
        """Assess the significance of topic drift."""
        if drift_score < 0.2:
            return "Stable - Your knowledge focus has remained consistent"
        elif drift_score < 0.5:
            return "Moderate shift - You've expanded into new topic areas"
        elif drift_score < 0.7:
            return "Significant shift - Your focus has changed substantially"
        else:
            return "Major transformation - Your knowledge base has evolved dramatically"


topic_evolution_service = TopicEvolutionService
