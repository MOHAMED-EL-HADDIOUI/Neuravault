from fastapi import APIRouter, Depends, HTTPException, Body
from sqlalchemy.orm import Session
from uuid import UUID
import uuid
from typing import List, Optional

from ...api.deps import require_vault_access, require_vault_owner
from ...api.v1.auth import get_current_user
from ...core.database import get_db
from ...models.user import User
from ...models.vault import Vault
from ...models.document import Document

router = APIRouter(prefix="/vaults", tags=["vaults"])

@router.post("")
async def create_vault(
    name: str = Body(..., embed=True),
    description: Optional[str] = Body(None),
    is_shared: bool = Body(False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new knowledge vault."""
    vault = Vault(
        id=uuid.uuid4(),
        user_id=current_user.id,
        name=name,
        description=description,
        is_shared=is_shared
    )
    db.add(vault)
    db.commit()
    db.refresh(vault)

    return {
        "id": str(vault.id),
        "name": name,
        "description": description,
        "is_shared": is_shared,
        "created_at": vault.created_at.isoformat() if vault.created_at else None
    }

@router.get("/{vault_id}")
async def get_vault(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a vault by ID."""
    vault = require_vault_access(db, vault_id, current_user.id)

    return {
        "id": str(vault.id),
        "name": vault.name,
        "description": vault.description,
        "is_shared": vault.is_shared,
        "created_at": vault.created_at.isoformat() if vault.created_at else None,
        "document_count": db.query(Document).filter(Document.vault_id == vault_id).count()
    }

@router.get("/me")
async def list_current_user_vaults(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all vaults owned by the current user."""
    vaults = (
        db.query(Vault)
        .filter(Vault.user_id == current_user.id)
        .order_by(Vault.created_at.desc())
        .all()
    )

    return {
        "vaults": [
            {
                "id": str(v.id),
                "name": v.name,
                "description": v.description,
                "is_shared": v.is_shared,
                "created_at": v.created_at.isoformat() if v.created_at else None
            }
            for v in vaults
        ]
    }

@router.get("/user/{user_id}")
async def list_user_vaults(
    user_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Backward-compatible alias for the current user's owned vaults."""
    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Can only list your own vaults")

    vaults = db.query(Vault).filter(
        Vault.user_id == current_user.id
    ).order_by(Vault.created_at.desc()).all()

    return {
        "vaults": [
            {
                "id": str(v.id),
                "name": v.name,
                "description": v.description,
                "is_shared": v.is_shared,
                "created_at": v.created_at.isoformat() if v.created_at else None
            }
            for v in vaults
        ]
    }

@router.delete("/{vault_id}")
async def delete_vault(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a vault and all its contents."""
    vault = require_vault_owner(db, vault_id, current_user.id)

    db.delete(vault)
    db.commit()

    return {"message": "Vault deleted successfully"}

@router.put("/{vault_id}")
async def update_vault(
    vault_id: UUID,
    name: Optional[str] = Body(None),
    description: Optional[str] = Body(None),
    is_shared: Optional[bool] = Body(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Update vault metadata."""
    vault = require_vault_owner(db, vault_id, current_user.id)

    if name is not None:
        vault.name = name
    if description is not None:
        vault.description = description
    if is_shared is not None:
        vault.is_shared = is_shared

    db.commit()
    db.refresh(vault)

    return {
        "id": str(vault.id),
        "name": vault.name,
        "description": vault.description,
        "is_shared": vault.is_shared
    }
