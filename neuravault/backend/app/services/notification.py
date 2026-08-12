from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk


class NotificationService:
    """
    Proactive notification service for reminders and suggestions.
    Monitors vault health and generates actionable insights.
    """

    def __init__(self, db: Session):
        self.db = db
        self.forgotten_days_threshold = 60
        self.stale_document_days = 30

    async def get_notifications(
        self, vault_id: str, user_id: str, limit: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Get proactive notifications for a user.
        """
        notifications = []

        # Get forgotten notes reminders
        forgotten = await self._get_forgotten_notes(vault_id)
        notifications.extend(forgotten)

        # Get new content alerts
        new_content = await self._get_new_content_alerts(vault_id)
        notifications.extend(new_content)

        # Get ingestion suggestions
        suggestions = await self._get_ingestion_suggestions(vault_id)
        notifications.extend(suggestions)

        # Sort by priority and recency
        notifications.sort(
            key=lambda x: (-x.get("priority", 0), x.get("created_at", "")), reverse=True
        )

        return notifications[:limit]

    async def _get_forgotten_notes(self, vault_id: str) -> List[Dict[str, Any]]:
        """
        Find documents that haven't been accessed recently.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=self.forgotten_days_threshold)

        documents = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id,
                Document.status == DocumentStatus.READY,
                Document.updated_at < cutoff_date,
            )
            .all()
        )

        notifications = []
        for doc in documents:
            days_since = (
                datetime.utcnow() - (doc.updated_at or datetime.utcnow())
            ).days
            notifications.append(
                {
                    "type": "reminder",
                    "title": "Time to revisit?",
                    "message": f"You haven't looked at '{doc.title or 'Untitled'}' in {days_since} days",
                    "document_id": str(doc.id),
                    "priority": min(days_since / 60, 1.0),
                    "action_url": f"/vault/{vault_id}/document/{doc.id}",
                    "action_label": "Review now",
                    "created_at": datetime.utcnow().isoformat(),
                }
            )

        return notifications

    async def _get_new_content_alerts(self, vault_id: str) -> List[Dict[str, Any]]:
        """
        Find recently added documents that might contradict existing notes.
        """
        recent_cutoff = datetime.utcnow() - timedelta(days=7)

        recent_docs = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id,
                Document.status == DocumentStatus.READY,
                Document.created_at >= recent_cutoff,
            )
            .all()
        )

        notifications = []

        # Check for high-importance recent additions
        for doc in recent_docs:
            word_count = doc.word_count or 0
            if word_count > 1000:  # Long document
                notifications.append(
                    {
                        "type": "alert",
                        "title": "New document processed",
                        "message": f"'{doc.title or 'Untitled'}' ({word_count} words) is ready for review",
                        "document_id": str(doc.id),
                        "priority": 0.6,
                        "action_url": f"/vault/{vault_id}/document/{doc.id}",
                        "action_label": "Read now",
                        "created_at": datetime.utcnow().isoformat(),
                    }
                )

        return notifications

    async def _get_ingestion_suggestions(self, vault_id: str) -> List[Dict[str, Any]]:
        """
        Suggest content to ingest based on vault gaps.
        """
        # Analyze source type distribution
        source_counts = {}
        documents = (
            self.db.query(Document)
            .filter(
                Document.vault_id == vault_id, Document.status == DocumentStatus.READY
            )
            .all()
        )

        for doc in documents:
            source_type = (
                doc.source_type.value
                if hasattr(doc.source_type, "value")
                else str(doc.source_type)
            )
            source_counts[source_type] = source_counts.get(source_type, 0) + 1

        suggestions = []

        # Suggest variety if heavily skewed
        total = sum(source_counts.values()) or 1
        for source_type, count in source_counts.items():
            ratio = count / total
            if ratio > 0.8 and total > 5:  # Over 80% from one source
                if source_type == "note":
                    suggestions.append(
                        {
                            "type": "suggestion",
                            "title": "Expand your sources",
                            "message": f"Most of your vault is notes. Consider adding documents, URLs, or other sources for richer context.",
                            "priority": 0.4,
                            "action_url": f"/vault/{vault_id}/documents",
                            "action_label": "Add content",
                            "created_at": datetime.utcnow().isoformat(),
                        }
                    )
                break

        return suggestions

    async def get_digest_preview(
        self, vault_id: str, period_days: int = 7
    ) -> Dict[str, Any]:
        """
        Generate a preview of the weekly/monthly digest.
        """
        cutoff_date = datetime.utcnow() - timedelta(days=period_days)

        recent_docs = (
            self.db.query(Document)
            .filter(Document.vault_id == vault_id, Document.created_at >= cutoff_date)
            .all()
        )

        by_source = {}
        total_words = 0
        for doc in recent_docs:
            source_type = (
                doc.source_type.value
                if hasattr(doc.source_type, "value")
                else "unknown"
            )
            if source_type not in by_source:
                by_source[source_type] = {"count": 0, "words": 0}
            by_source[source_type]["count"] += 1
            by_source[source_type]["words"] += doc.word_count or 0
            total_words += doc.word_count or 0

        return {
            "period_days": period_days,
            "total_documents": len(recent_docs),
            "total_words": total_words,
            "by_source": by_source,
            "top_documents": [
                {"id": str(d.id), "title": d.title, "word_count": d.word_count}
                for d in sorted(
                    recent_docs, key=lambda x: x.word_count or 0, reverse=True
                )[:5]
            ],
        }

    def get_weekly_stats(
        self, user_id: str, period_start: datetime, period_end: datetime
    ) -> Dict[str, int]:
        """Get weekly statistics for digest email."""
        from app.models.vault import Vault
        from app.models.chat import ChatSession

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        docs_added = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.created_at >= period_start,
                Document.created_at <= period_end,
            )
            .count()
        )

        searches = (
            self.db.query(ChatSession)
            .filter(
                ChatSession.user_id == user_id,
                ChatSession.created_at >= period_start,
                ChatSession.created_at <= period_end,
            )
            .count()
        )

        return {
            "documents_added": docs_added,
            "searches_made": searches,
            "insights_generated": docs_added // 3,
        }

    def get_recent_documents(
        self, user_id: str, period_start: datetime, period_end: datetime
    ) -> list:
        """Get recent documents for digest email."""
        docs = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.status == DocumentStatus.READY,
                Document.created_at >= period_start,
                Document.created_at <= period_end,
            )
            .order_by(Document.created_at.desc())
            .limit(5)
            .all()
        )

        result = []
        for doc in docs:
            excerpt = (doc.raw_text or "")[:150] + "..." if doc.raw_text else ""
            source_type = (
                doc.source_type.value
                if hasattr(doc.source_type, "value")
                else str(doc.source_type)
            )
            result.append(
                {
                    "title": doc.title or "Untitled",
                    "excerpt": excerpt,
                    "created_at": doc.created_at,
                    "source_type": source_type,
                    "tags": [],
                }
            )
        return result

    def get_top_tags(self, user_id: str, limit: int = 10) -> list:
        """Get top tags by usage."""
        from app.models.tag import Tag, DocumentTag
        from app.models.vault import Vault
        from sqlalchemy import func

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        tag_counts = (
            self.db.query(Tag.name, func.count(DocumentTag.tag_id).label("count"))
            .join(DocumentTag, Tag.id == DocumentTag.tag_id)
            .join(Document, DocumentTag.document_id == Document.id)
            .filter(Tag.vault_id.in_(vault_ids))
            .group_by(Tag.name)
            .order_by(func.count(DocumentTag.tag_id).desc())
            .limit(limit)
            .all()
        )

        return [{"name": name, "count": count} for name, count in tag_counts]

    def get_ai_insights(
        self, user_id: str, period_start: datetime, period_end: datetime
    ) -> list:
        """Get AI-generated insights for the period."""
        from app.models.vault import Vault

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        docs_count = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.created_at >= period_start,
                Document.created_at <= period_end,
            )
            .count()
        )

        if docs_count == 0:
            return [
                {
                    "title": "No new content this week",
                    "description": "Add documents to your vault to generate insights.",
                }
            ]

        insights = []
        if docs_count >= 5:
            insights.append(
                {
                    "title": "Great week of learning!",
                    "description": f"You added {docs_count} documents this week. Keep building your knowledge base!",
                }
            )

        total_docs = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.status == DocumentStatus.READY,
            )
            .count()
        )
        insights.append(
            {
                "title": "Knowledge growing",
                "description": f"Your vault now contains {total_docs} documents total.",
            }
        )

        return insights[:3]

    def get_forgotten_notes(self, user_id: str, days_threshold: int = 14) -> list:
        """Get documents not accessed in a while."""
        from app.models.vault import Vault

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        cutoff = datetime.utcnow() - timedelta(days=days_threshold)

        docs = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.vault_id.in_(vault_ids),
                Document.status == DocumentStatus.READY,
                Document.updated_at < cutoff,
            )
            .order_by(Document.updated_at.asc())
            .limit(3)
            .all()
        )

        return [
            {
                "document_title": doc.title or "Untitled",
                "excerpt": (doc.raw_text or "")[:150] + "..." if doc.raw_text else "",
                "last_viewed": doc.updated_at or doc.created_at,
            }
            for doc in docs
        ]

    def get_monthly_stats(self, user_id: str, month: int, year: int) -> Dict[str, Any]:
        """Get monthly statistics for digest email."""
        from app.models.vault import Vault
        from app.models.chat import ChatSession

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        docs_added = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.created_at >= start_date,
                Document.created_at <= end_date,
            )
            .count()
        )

        total_docs = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.status == DocumentStatus.READY,
            )
            .count()
        )

        searches = (
            self.db.query(ChatSession)
            .filter(
                ChatSession.user_id == user_id,
                ChatSession.created_at >= start_date,
                ChatSession.created_at <= end_date,
            )
            .count()
        )

        hours_saved = (docs_added * 2) + (searches * 0.25)

        return {
            "total_documents": total_docs,
            "documents_added": docs_added,
            "searches_made": searches,
            "questions_asked": searches,
            "hours_saved": round(hours_saved, 1),
            "connections": min(total_docs * 2, 100),
        }

    def get_top_topics(self, user_id: str, month: int, year: int) -> list:
        """Get top research topics for the month."""
        from app.models.tag import Tag, DocumentTag
        from app.models.vault import Vault
        from sqlalchemy import func

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)

        vault_ids = [
            v.id for v in self.db.query(Vault).filter(Vault.user_id == user_id).all()
        ]

        tag_counts = (
            self.db.query(Tag.name, func.count(DocumentTag.tag_id).label("count"))
            .join(DocumentTag, Tag.id == DocumentTag.tag_id)
            .join(Document, DocumentTag.document_id == Document.id)
            .filter(
                Tag.vault_id.in_(vault_ids),
                Document.created_at >= start_date,
                Document.created_at <= end_date,
            )
            .group_by(Tag.name)
            .order_by(func.count(DocumentTag.tag_id).desc())
            .limit(8)
            .all()
        )

        result = []
        for i, (name, count) in enumerate(tag_counts):
            if i == 0:
                size = "large"
            elif i < 4:
                size = "medium"
            else:
                size = "small"
            result.append({"name": name, "count": count, "size": size})
        return result

    def get_activity_timeline(self, user_id: str, month: int, year: int) -> list:
        """Get activity timeline for the month."""
        from app.models.vault import Vault

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)

        docs = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.created_at >= start_date,
                Document.created_at <= end_date,
            )
            .order_by(Document.created_at.desc())
            .limit(5)
            .all()
        )

        timeline = []
        for doc in docs:
            source_type = (
                doc.source_type.value
                if hasattr(doc.source_type, "value")
                else str(doc.source_type)
            )
            timeline.append(
                {
                    "title": f"Added: {doc.title or 'Untitled'}",
                    "description": f"A new {source_type} document was processed",
                    "date": doc.created_at.strftime("%B %d, %Y")
                    if doc.created_at
                    else "",
                }
            )
        return timeline

    def get_achievement(
        self, user_id: str, month: int, year: int
    ) -> Optional[Dict[str, str]]:
        """Get achievement for the month."""
        from app.models.vault import Vault

        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(seconds=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(seconds=1)

        docs_count = (
            self.db.query(Document)
            .filter(
                Document.user_id == user_id,
                Document.created_at >= start_date,
                Document.created_at <= end_date,
            )
            .count()
        )

        if docs_count >= 50:
            return {
                "title": "Knowledge Master",
                "description": f"You added {docs_count} documents this month! Incredible dedication.",
            }
        elif docs_count >= 20:
            return {
                "title": "Research Champion",
                "description": f"{docs_count} documents added this month. You're on fire!",
            }
        elif docs_count >= 5:
            return {
                "title": "Getting Started",
                "description": f"You added {docs_count} documents. Keep building momentum!",
            }
        return None


# Factory function to create service instance with database session
def get_notification_service(db):
    """Create a NotificationService instance with database session."""
    return NotificationService(db)
