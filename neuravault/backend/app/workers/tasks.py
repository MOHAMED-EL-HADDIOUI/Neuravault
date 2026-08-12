import asyncio
from celery import Task
from app.workers.celery_app import celery_app
from app.services.ingestion import IngestionService
from app.services.embedding import embedding_service
from app.core.database import SessionLocal
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
import uuid


@celery_app.task(bind=True, queue="ingestion", max_retries=3, default_retry_delay=60)
def process_document_task(self, document_id: str):
    """
    Celery task to process a document asynchronously.
    Extracts text, chunks, and generates embeddings.
    """
    db = SessionLocal()
    try:
        document = db.query(Document).filter(Document.id == document_id).first()
        if not document:
            return {"error": "Document not found"}

        ingestion_service = IngestionService(db)
        asyncio.run(ingestion_service.process_document(document))

        return {
            "document_id": document_id,
            "status": document.status.value if hasattr(document.status, 'value') else str(document.status),
            "chunks_created": db.query(Chunk)
            .filter(Chunk.document_id == document_id)
            .count(),
        }
    except Exception as e:
        db.query(Document).filter(Document.id == document_id).update(
            {"status": DocumentStatus.FAILED, "error_message": str(e)}
        )
        db.commit()
        try:
            self.retry(exc=e)
        except self.MaxRetriesExceededError:
            pass
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="embedding")
def embed_chunks_task(self, document_id: str, chunk_ids: list):
    """
    Celery task to generate embeddings for chunks.
    Batched for efficiency with retry logic.
    """
    db = SessionLocal()
    try:
        chunks = db.query(Chunk).filter(Chunk.id.in_(chunk_ids)).all()
        if not chunks:
            return {"error": "No chunks found"}

        texts = [c.content for c in chunks]
        embeddings = embedding_service.batch_embed(texts, batch_size=50)

        for i, chunk in enumerate(chunks):
            chunk.embedding = embeddings[i]

        db.commit()

        return {"document_id": document_id, "chunks_embedded": len(chunks)}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="default")
def build_knowledge_graph_task(self, vault_id: str, threshold: float = 0.75):
    """
    Celery task to build knowledge graph for a vault.
    Runs periodically or on demand.
    """
    from app.services.graph import GraphService

    db = SessionLocal()
    try:
        graph_service = GraphService(db)
        edges = graph_service.build_graph(vault_id, threshold=threshold)

        return {"vault_id": vault_id, "edges_created": len(edges)}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="default")
def auto_tag_vault_task(self, vault_id: str, n_clusters: int = 20):
    """
    Celery task to auto-generate tags for a vault.
    """
    from app.services.tagging import TaggingService

    db = SessionLocal()
    try:
        tagging_service = TaggingService(db)
        tags = tagging_service.auto_tag_vault(vault_id, n_clusters=n_clusters)

        return {"vault_id": vault_id, "tags_created": len(tags)}
    except Exception as e:
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="default")
def send_weekly_digest_task(self, user_id: str):
    """
    Celery task to send weekly knowledge digest email to a user.
    Runs every Monday at 9 AM via celery-beat schedule.
    """
    from app.services.notification import NotificationService
    from app.services.email_template import EmailTemplateRenderer
    from app.models.user import User
    from datetime import datetime, timedelta
    import logging

    logger = logging.getLogger(__name__)
    db = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return {"error": "User not found or inactive"}

        notification_service = NotificationService(db)
        renderer = EmailTemplateRenderer()

        period_end = datetime.utcnow()
        period_start = period_end - timedelta(days=7)

        stats = notification_service.get_weekly_stats(user_id, period_start, period_end)
        recent_docs = notification_service.get_recent_documents(
            user_id, period_start, period_end
        )
        top_tags = notification_service.get_top_tags(user_id, limit=10)
        insights = notification_service.get_ai_insights(
            user_id, period_start, period_end
        )
        reminders = notification_service.get_forgotten_notes(user_id, days_threshold=14)

        html_content = renderer.render_weekly_digest(
            user_name=user.name or "there",
            period_start=period_start,
            period_end=period_end,
            stats=stats,
            recent_documents=recent_docs,
            top_tags=top_tags,
            insights=insights,
            reminders=reminders,
        )

        logger.info(f"Sending weekly digest to user {user_id}")
        _send_email_sync(user.email, "Your Weekly Knowledge Digest", html_content)

        return {"user_id": user_id, "status": "sent"}
    except Exception as e:
        logger.error(f"Failed to send weekly digest to user {user_id}: {e}")
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="default")
def send_monthly_digest_task(self, user_id: str):
    """
    Celery task to send monthly knowledge report email.
    Runs on the 1st of each month via celery-beat schedule.
    """
    from app.services.notification import NotificationService
    from app.services.email_template import EmailTemplateRenderer
    from app.models.user import User
    from datetime import datetime
    import calendar
    import logging

    logger = logging.getLogger(__name__)
    db = SessionLocal()

    try:
        user = db.query(User).filter(User.id == user_id).first()
        if not user or not user.is_active:
            return {"error": "User not found or inactive"}

        notification_service = NotificationService(db)
        renderer = EmailTemplateRenderer()

        now = datetime.utcnow()
        month = now.month
        year = now.year

        stats = notification_service.get_monthly_stats(user_id, month, year)
        top_topics = notification_service.get_top_topics(user_id, month, year)
        activity_timeline = notification_service.get_activity_timeline(
            user_id, month, year
        )
        achievement = notification_service.get_achievement(user_id, month, year)

        html_content = renderer.render_monthly_digest(
            user_name=user.name or "there",
            month=month,
            year=year,
            stats=stats,
            top_topics=top_topics,
            activity_timeline=activity_timeline,
            achievement=achievement,
        )

        logger.info(f"Sending monthly digest to user {user_id}")
        _send_email_sync(user.email, "Your Monthly Knowledge Report", html_content)

        return {"user_id": user_id, "status": "sent"}
    except Exception as e:
        logger.error(f"Failed to send monthly digest to user {user_id}: {e}")
        return {"error": str(e)}
    finally:
        db.close()


@celery_app.task(bind=True, queue="default")
def send_digest_batch_task(self, user_ids: list):
    """
    Celery task to send digest emails to a batch of users.
    Used by celery-beat to dispatch to multiple users efficiently.
    """
    results = []
    for user_id in user_ids:
        result = send_weekly_digest_task.apply_async(args=[user_id])
        results.append({"user_id": user_id, "task_id": result.id})
    return {"batch_size": len(user_ids), "tasks": results}


def _send_email_sync(to_email: str, subject: str, html_content: str):
    """
    Synchronous email sender. In production, replace with
    SendGrid, AWS SES, or any async email service.
    """
    import os

    if os.environ.get("SMTP_HOST"):
        import smtplib
        from email.mime.text import MIMEText
        from email.mime.multipart import MIMEMultipart

        smtp_host = os.environ["SMTP_HOST"]
        smtp_port = int(os.environ.get("SMTP_PORT", "587"))
        smtp_user = os.environ["SMTP_USER"]
        smtp_password = os.environ["SMTP_PASSWORD"]
        from_email = os.environ.get("SMTP_FROM", smtp_user)

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = from_email
        msg["To"] = to_email

        text_part = MIMEText(html_content, "html")
        msg.attach(text_part)

        with smtplib.SMTP(smtp_host, smtp_port) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(from_email, [to_email], msg.as_string())
    else:
        import logging

        logging.getLogger(__name__).info(
            f"[EMAIL MOCK] To: {to_email} | Subject: {subject} | "
            f"Content length: {len(html_content)} chars"
        )
