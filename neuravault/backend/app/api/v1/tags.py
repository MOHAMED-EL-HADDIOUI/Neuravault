from fastapi import APIRouter, Depends, HTTPException, Body, Query
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional, Dict, Any

from app.core.database import get_db
from app.models.user import User
from app.models.tag import Tag, DocumentTag
from app.services.tagging import TaggingService
from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/tags", tags=["tags"])


@router.get("/{vault_id}")
async def list_tags(
    vault_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List all tags in a vault.

    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)
    tags = db.query(Tag).filter(Tag.vault_id == vault_id).all()

    return {
        "tags": [
            {
                "id": str(t.id),
                "name": t.name,
                "color": t.color,
                "is_auto": t.is_auto,
                "created_at": t.created_at.isoformat() if t.created_at else None
            }
            for t in tags
        ]
    }


@router.post("")
async def create_tag(
    vault_id: UUID = Query(...),
    name: str = Body(..., embed=True),
    color: Optional[str] = Body("#3B82F6"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Create a new tag in a vault.

    Requires authentication and editor-level vault access.
    """
    require_vault_access(db, vault_id, current_user.id, required_role="editor")

    # Check for duplicate
    existing = db.query(Tag).filter(
        Tag.vault_id == vault_id,
        Tag.name == name
    ).first()
    if existing:
        raise HTTPException(status_code=400, detail="Tag already exists")

    tag = Tag(
        vault_id=vault_id,
        name=name,
        color=color,
        is_auto=False
    )
    db.add(tag)
    db.commit()
    db.refresh(tag)

    return {
        "id": str(tag.id),
        "name": name,
        "color": color
    }


@router.delete("/{tag_id}")
async def delete_tag(
    tag_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Delete a tag.

    Requires authentication and editor-level vault access.
    """
    tag = db.query(Tag).filter(Tag.id == tag_id).first()
    if not tag:
        raise HTTPException(status_code=404, detail="Tag not found")

    # Enforce vault access before deletion
    require_vault_access(db, tag.vault_id, current_user.id, required_role="editor")

    db.delete(tag)
    db.commit()

    return {"message": "Tag deleted successfully"}


@router.post("/auto-generate")
async def auto_generate_tags(
    vault_id: UUID = Query(...),
    n_clusters: int = Body(20),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Auto-generate tags for a vault using k-means clustering.

    Requires authentication and editor-level vault access.
    """
    require_vault_access(db, vault_id, current_user.id, required_role="editor")

    tagging_service = TaggingService(db)
    tags = tagging_service.auto_tag_vault(
        str(vault_id),
        n_clusters=n_clusters,
        confidence_threshold=0.75
    )

    return {
        "tags_created": tags,
        "vault_id": str(vault_id)
    }


@router.post("/suggest")
async def suggest_tags(
    text: str = Body(..., embed=True),
    top_k: int = 5,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Suggest tags for a piece of text.

    Requires authentication. Does not access any specific vault.
    """
    tagging_service = TaggingService(db)
    suggestions = tagging_service.suggest_tags(text, top_k=top_k)

    return {"suggestions": suggestions}