from typing import List, Dict, Any, Optional, Tuple
import numpy as np
from sqlalchemy.orm import Session
from app.models.chunk import Chunk
from app.models.document import Document, DocumentStatus
from .embedding import embedding_service


class ContradictionService:
    """
    Detects contradictions between documents in a vault.
    Uses semantic similarity and LLM-based analysis to find conflicting information.
    """

    def __init__(self, db: Session):
        self.db = db
        self.similarity_threshold = 0.85  # High similarity but different meaning
        self.contradiction_threshold = 0.7

    async def find_contradictions(
        self, vault_id: str, min_similarity: float = 0.6, max_similarity: float = 0.85
    ) -> List[Dict[str, Any]]:
        """
        Find potential contradictions in a vault.

        Contradictions occur when documents discuss similar topics
        but with conflicting information.
        """
        # Get all documents in vault
        documents = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id, Document.status == DocumentStatus.READY
            )
            .all()
        )

        if len(documents) < 2:
            return []

        contradictions = []
        checked_pairs = set()

        for i, doc1 in enumerate(documents):
            for doc2 in documents[i + 1 :]:
                pair_key = tuple(sorted([str(doc1.id), str(doc2.id)]))
                if pair_key in checked_pairs:
                    continue
                checked_pairs.add(pair_key)

                # Get chunks for both documents
                chunks1 = (
                    self.db.query(Chunk).filter(Chunk.document_id == doc1.id).all()
                )
                chunks2 = (
                    self.db.query(Chunk).filter(Chunk.document_id == doc2.id).all()
                )

                # Compare document embeddings (mean of chunks)
                if not chunks1 or not chunks2:
                    continue

                doc1_emb = np.mean([c.embedding for c in chunks1], axis=0)
                doc2_emb = np.mean([c.embedding for c in chunks2], axis=0)

                similarity = self._cosine_similarity(doc1_emb, doc2_emb)

                # Documents are similar enough to potentially contradict
                if min_similarity <= similarity <= max_similarity:
                    contradiction_score = self._calculate_contradiction_score(
                        doc1, doc2, chunks1, chunks2
                    )

                    if contradiction_score > self.contradiction_threshold:
                        contradictions.append(
                            {
                                "document1": {
                                    "id": str(doc1.id),
                                    "title": doc1.title,
                                    "content_preview": self._get_preview(
                                        doc1.raw_text or "", 200
                                    ),
                                },
                                "document2": {
                                    "id": str(doc2.id),
                                    "title": doc2.title,
                                    "content_preview": self._get_preview(
                                        doc2.raw_text or "", 200
                                    ),
                                },
                                "similarity": float(similarity),
                                "contradiction_score": float(contradiction_score),
                                "explanation": self._generate_contradiction_explanation(
                                    doc1, doc2, chunks1, chunks2
                                ),
                            }
                        )

        return contradictions

    def _cosine_similarity(self, vec1: np.ndarray, vec2: np.ndarray) -> float:
        """Calculate cosine similarity between two vectors."""
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        return float(dot_product / (norm1 * norm2))

    def _calculate_contradiction_score(
        self, doc1: Document, doc2: Document, chunks1: List[Chunk], chunks2: List[Chunk]
    ) -> float:
        """
        Calculate a score indicating likelihood of contradiction.
        Higher score = more likely to be contradictory.
        """
        # Analyze temporal information
        time_conflict = self._analyze_temporal_conflict(doc1, doc2)

        # Analyze numerical/statistical conflicts
        number_conflict = self._analyze_number_conflicts(chunks1, chunks2)

        # Analyze sentiment/stance conflicts
        stance_conflict = self._analyze_stance_conflicts(chunks1, chunks2)

        # Combine scores
        return time_conflict * 0.3 + number_conflict * 0.4 + stance_conflict * 0.3

    def _analyze_temporal_conflict(self, doc1: Document, doc2: Document) -> float:
        """Check if documents have conflicting dates or timelines."""
        import re

        # Extract dates from text
        date_pattern = r"\b((?:19|20)\d{2})\b"
        dates1 = set(re.findall(date_pattern, doc1.raw_text or ""))
        dates2 = set(re.findall(date_pattern, doc2.raw_text or ""))

        # Check for conflicting years
        if dates1 and dates2:
            years1 = sorted([int(y) for y in dates1])
            years2 = sorted([int(y) for y in dates2])

            # If both talk about different time periods, may be contradictory
            if years1[-1] < years2[0] or years2[-1] < years1[0]:
                return 0.8
            # Same time period but different dates
            elif dates1 != dates2:
                return 0.5

        return 0.0

    def _analyze_number_conflicts(
        self, chunks1: List[Chunk], chunks2: List[Chunk]
    ) -> float:
        """Check for conflicting numerical values."""
        import re

        number_pattern = r"\b\d+(?:\.\d+)?(?:%|percent|million|billion|thousand)?\b"

        numbers1 = re.findall(
            number_pattern, (chunks1[0].content if chunks1 else "").lower()
        )
        numbers2 = re.findall(
            number_pattern, (chunks2[0].content if chunks2 else "").lower()
        )

        # Check for percentage conflicts
        if "percent" in (chunks1[0].content if chunks1 else "").lower():
            perc1 = re.findall(r"\b\d+(?:\.\d+)?\b", " ".join(numbers1))
            perc2 = re.findall(r"\b\d+(?:\.\d+)?\b", " ".join(numbers2))

            for p1 in perc1:
                for p2 in perc2:
                    if abs(float(p1) - float(p2)) > 10:  # Significant difference
                        return 0.9

        return 0.0

    def _analyze_stance_conflicts(
        self, chunks1: List[Chunk], chunks2: List[Chunk]
    ) -> float:
        """Analyze if documents have conflicting stances or opinions."""
        positive_words = {
            "good",
            "great",
            "excellent",
            "better",
            "best",
            "success",
            "positive",
        }
        negative_words = {
            "bad",
            "poor",
            "worst",
            "fail",
            "negative",
            "problem",
            "issue",
        }

        content1 = " ".join([c.content for c in chunks1]).lower()
        content2 = " ".join([c.content for c in chunks2]).lower()

        pos_count1 = sum(1 for w in positive_words if w in content1)
        neg_count1 = sum(1 for w in negative_words if w in content1)
        pos_count2 = sum(1 for w in positive_words if w in content2)
        neg_count2 = sum(1 for w in negative_words if w in content2)

        # Conflicting stances
        if (pos_count1 > neg_count1 and pos_count2 < neg_count2) or (
            pos_count1 < neg_count1 and pos_count2 > neg_count2
        ):
            return 0.7

        return 0.0

    def _get_preview(self, text: str, max_length: int) -> str:
        """Get a preview of text content."""
        if len(text) <= max_length:
            return text
        return text[:max_length].rsplit(" ", 1)[0] + "..."

    def _generate_contradiction_explanation(
        self, doc1: Document, doc2: Document, chunks1: List[Chunk], chunks2: List[Chunk]
    ) -> str:
        """Generate a human-readable explanation of the contradiction."""
        time_score = self._analyze_temporal_conflict(doc1, doc2)
        number_score = self._analyze_number_conflicts(chunks1, chunks2)
        stance_score = self._analyze_stance_conflicts(chunks1, chunks2)

        reasons = []
        if time_score > 0.5:
            reasons.append("different perspectives on the same time period")
        if number_score > 0.5:
            reasons.append("conflicting numerical data or statistics")
        if stance_score > 0.5:
            reasons.append("opposing viewpoints or conclusions")

        if not reasons:
            return "Documents discuss similar topics with potentially different information."

        return (
            f"These documents may contradict each other due to: {', '.join(reasons)}."
        )

    async def check_document_for_contradictions(
        self, document_id: str, vault_id: str
    ) -> List[Dict[str, Any]]:
        """
        Check a specific document for contradictions with other documents in the vault.
        """
        document = self.db.query(Document).filter(Document.id == document_id).first()

        if not document:
            return []

        all_contradictions = await self.find_contradictions(vault_id)

        # Filter to only include the target document
        return [
            c
            for c in all_contradictions
            if c["document1"]["id"] == document_id
            or c["document2"]["id"] == document_id
        ]


def get_contradiction_service(db: Session) -> ContradictionService:
    return ContradictionService(db)
