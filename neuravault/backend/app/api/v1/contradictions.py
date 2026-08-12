from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from uuid import UUID

from app.core.database import get_db
from app.models.user import User
from app.services.contradiction import ContradictionService
from app.api.deps import require_vault_access, require_document_access
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/contradictions", tags=["contradictions"])


@router.get("/vault/{vault_id}")
async def get_contradictions(
    vault_id: UUID,
    min_similarity: float = Query(
        0.6, description="Minimum document similarity (0-1)"
    ),
    max_similarity: float = Query(
        0.85, description="Maximum document similarity (0-1)"
    ),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Find potential contradictions between documents in a vault.

    Contradictions are detected when documents discuss similar topics
    but contain conflicting information.
    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)

    service = ContradictionService(db)
    contradictions = await service.find_contradictions(
        vault_id=str(vault_id),
        min_similarity=min_similarity,
        max_similarity=max_similarity,
    )

    return {"contradictions": contradictions, "total": len(contradictions)}


@router.get("/document/{document_id}")
async def get_document_contradictions(
    document_id: UUID,
    vault_id: UUID = Query(..., description="Vault ID for context"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Check a specific document for contradictions with other documents.

    Requires authentication and document access.
    """
    # Enforce document access (which internally validates vault access)
    require_document_access(db, document_id, current_user.id)

    service = ContradictionService(db)
    contradictions = await service.check_document_for_contradictions(
        document_id=str(document_id), vault_id=str(vault_id)
    )

    return {
        "document_id": str(document_id),
        "contradictions": contradictions,
        "total": len(contradictions),
    }