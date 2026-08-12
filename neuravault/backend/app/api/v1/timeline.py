from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import Optional
from uuid import UUID

from app.core.database import get_db
from app.models.user import User
from app.services.topic_evolution import TopicEvolutionService
from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/timeline", tags=["timeline"])


@router.get("/vault/{vault_id}")
async def get_topic_timeline(
    vault_id: UUID,
    periods: int = Query(
        6, description="Number of time periods to analyze", ge=3, le=12
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get topic evolution timeline for a vault.

    Shows how topics change over time with topic shifts,
    emerging themes, and declining interests.
    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)

    service = TopicEvolutionService(db)
    timeline = await service.get_topic_timeline(
        vault_id=str(vault_id), time_periods=periods
    )

    return timeline


@router.get("/vault/{vault_id}/drift")
async def get_topic_drift(
    vault_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Calculate the topic drift score for a vault.

    Returns a score indicating how much the topic focus
    has shifted between early and recent documents.
    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)

    service = TopicEvolutionService(db)
    drift = await service.get_topic_drift_score(vault_id=str(vault_id))

    return drift