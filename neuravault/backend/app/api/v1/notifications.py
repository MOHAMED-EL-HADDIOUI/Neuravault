from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.notification import NotificationService

router = APIRouter(prefix="/notifications", tags=["notifications"])


@router.get("/vault/{vault_id}")
async def get_notifications(
    vault_id: UUID,
    limit: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get proactive notifications and reminders for a vault.

    Returns:
    - Forgotten notes reminders
    - New content alerts
    - Ingestion suggestions
    """
    require_vault_access(db, vault_id, current_user.id)

    service = NotificationService(db)
    notifications = await service.get_notifications(
        vault_id=str(vault_id), user_id=str(current_user.id), limit=limit
    )

    return {
        "notifications": notifications,
        "total": len(notifications),
        "has_notifications": len(notifications) > 0,
    }


@router.get("/vault/{vault_id}/digest")
async def get_digest_preview(
    vault_id: UUID,
    period_days: int = Query(
        7, description="Period in days (7 for weekly, 30 for monthly)"
    ),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get a preview of the knowledge digest for a period.

    Useful for weekly/monthly email digests.
    """
    require_vault_access(db, vault_id, current_user.id)

    service = NotificationService(db)
    digest = await service.get_digest_preview(
        vault_id=str(vault_id), period_days=period_days
    )

    return digest
