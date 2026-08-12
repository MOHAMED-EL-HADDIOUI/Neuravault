from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func
from sqlalchemy.orm import Session
from uuid import UUID
import uuid
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator

from app.api.deps import require_vault_access, require_vault_owner
from app.api.v1.auth import get_current_user
from app.core.database import get_db
from app.core.security import sanitize_html
from app.models.user import User
from app.models.vault import Vault
from app.models.document import Document, DocumentStatus, SourceType
from app.models.vault_member import VaultMember

router = APIRouter(prefix="/vaults", tags=["vaults"])


def _get_accessible_vault_contexts(db: Session, current_user: User):
    owned_vaults = (
        db.query(Vault)
        .filter(Vault.user_id == current_user.id)
        .order_by(Vault.created_at.desc())
        .all()
    )
    shared_memberships = (
        db.query(VaultMember, Vault)
        .join(Vault, Vault.id == VaultMember.vault_id)
        .filter(VaultMember.user_id == current_user.id)
        .order_by(Vault.created_at.desc())
        .all()
    )

    contexts = [
        {
            "vault": vault,
            "role": "owner",
            "is_owner": True,
        }
        for vault in owned_vaults
    ]

    seen_vault_ids = {str(vault.id) for vault in owned_vaults}
    for membership, vault in shared_memberships:
        vault_id = str(vault.id)
        if vault_id in seen_vault_ids:
            continue
        seen_vault_ids.add(vault_id)
        contexts.append(
            {
                "vault": vault,
                "role": membership.role.value
                if hasattr(membership.role, "value")
                else str(membership.role),
                "is_owner": False,
            }
        )

    return contexts


def _build_vault_dashboard_aggregates(db: Session, contexts):
    if not contexts:
        return {}, {}, 0, 0, set()

    vault_ids = [context["vault"].id for context in contexts]

    document_rows = (
        db.query(
            Document.vault_id,
            func.count(Document.id).label("document_count"),
            func.max(Document.created_at).label("last_activity"),
        )
        .filter(Document.vault_id.in_(vault_ids))
        .group_by(Document.vault_id)
        .all()
    )
    document_aggregates = {
        str(row.vault_id): {
            "document_count": int(row.document_count or 0),
            "last_activity": row.last_activity.isoformat() if row.last_activity else None,
        }
        for row in document_rows
    }

    member_sets = {}
    participant_ids = set()
    for context in contexts:
        vault = context["vault"]
        vault_id = str(vault.id)
        owner_id = str(vault.user_id)
        member_sets[vault_id] = {owner_id}
        participant_ids.add(owner_id)

    membership_rows = (
        db.query(VaultMember.vault_id, VaultMember.user_id)
        .filter(VaultMember.vault_id.in_(vault_ids))
        .all()
    )
    for vault_id, user_id in membership_rows:
        vault_id_str = str(vault_id)
        user_id_str = str(user_id)
        member_sets.setdefault(vault_id_str, set()).add(user_id_str)
        participant_ids.add(user_id_str)

    member_counts = {vault_id: len(user_ids) for vault_id, user_ids in member_sets.items()}

    total_bytes = (
        db.query(func.coalesce(func.sum(func.length(func.coalesce(Document.raw_text, ""))), 0))
        .filter(Document.vault_id.in_(vault_ids))
        .scalar()
        or 0
    )
    pending_tasks = (
        db.query(func.count(Document.id))
        .filter(
            Document.vault_id.in_(vault_ids),
            Document.status.in_([DocumentStatus.PENDING, DocumentStatus.PROCESSING]),
        )
        .scalar()
        or 0
    )

    return document_aggregates, member_counts, total_bytes, pending_tasks, participant_ids


def _serialize_accessible_vault(context, document_aggregates, member_counts):
    vault = context["vault"]
    vault_id = str(vault.id)
    aggregate = document_aggregates.get(vault_id, {})

    return {
        "vault_id": vault_id,
        "vault_name": vault.name,
        "description": vault.description,
        "role": context["role"],
        "is_owner": context["is_owner"],
        "is_shared": vault.is_shared,
        "created_at": vault.created_at.isoformat() if vault.created_at else None,
        "document_count": aggregate.get("document_count", 0),
        "member_count": member_counts.get(vault_id, 1),
        "last_activity": aggregate.get("last_activity")
        or (vault.created_at.isoformat() if vault.created_at else None),
    }


def _map_activity_metadata(document: Document):
    if document.source_type == SourceType.NOTE:
        return "note_created", "Created a note"
    if document.source_type == SourceType.URL:
        return "webclip_added", "Saved a web clip"
    if document.source_type == SourceType.EMAIL:
        return "email_ingested", "Ingested an email"

    source_label = (
        document.source_type.value
        if hasattr(document.source_type, "value")
        else str(document.source_type)
    ).upper()
    return "document_uploaded", f"Uploaded a {source_label} document"


class VaultCreate(BaseModel):
    """Vault creation request with input validation."""
    name: str = Field(..., min_length=1, max_length=200, description="Vault name")
    description: Optional[str] = Field(None, max_length=2000, description="Vault description")
    is_shared: bool = Field(False, description="Whether vault is shared")

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: str) -> str:
        """Sanitize and validate vault name."""
        if not v or not v.strip():
            raise ValueError("Vault name cannot be empty")

        # Remove HTML/script tags for XSS protection
        sanitized = sanitize_html(v.strip())

        if len(sanitized) > 200:
            raise ValueError("Vault name too long (max 200 characters)")

        if len(sanitized) == 0:
            raise ValueError("Vault name cannot be empty after sanitization")

        return sanitized

    @field_validator('description')
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        """Sanitize and validate vault description."""
        if v:
            sanitized = sanitize_html(v.strip())
            return sanitized[:2000] if sanitized else None
        return v


class VaultUpdate(BaseModel):
    """Vault update request with input validation."""
    name: Optional[str] = Field(None, min_length=1, max_length=200)
    description: Optional[str] = Field(None, max_length=2000)
    is_shared: Optional[bool] = None

    @field_validator('name')
    @classmethod
    def validate_name(cls, v: Optional[str]) -> Optional[str]:
        """Sanitize vault name if provided."""
        if v:
            sanitized = sanitize_html(v.strip())
            if len(sanitized) > 200:
                raise ValueError("Vault name too long")
            return sanitized
        return v

    @field_validator('description')
    @classmethod
    def validate_description(cls, v: Optional[str]) -> Optional[str]:
        """Sanitize description if provided."""
        if v:
            return sanitize_html(v.strip())[:2000]
        return v


@router.post("")
async def create_vault(
    vault_data: VaultCreate,  # ✅ SECURITY: Use Pydantic validation
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a new knowledge vault with input validation."""
    vault = Vault(
        id=uuid.uuid4(),
        user_id=current_user.id,
        name=vault_data.name,  # Already sanitized by Pydantic
        description=vault_data.description,
        is_shared=vault_data.is_shared
    )
    db.add(vault)
    db.commit()
    db.refresh(vault)

    return {
        "id": str(vault.id),
        "name": vault.name,
        "description": vault.description,
        "is_shared": vault.is_shared,
        "created_at": vault.created_at.isoformat() if vault.created_at else None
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


@router.get("/accessible")
async def list_accessible_vaults(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List vaults the current user can access, including shared vaults."""
    contexts = _get_accessible_vault_contexts(db, current_user)
    document_aggregates, member_counts, _, _, _ = _build_vault_dashboard_aggregates(
        db, contexts
    )
    vaults = [
        _serialize_accessible_vault(context, document_aggregates, member_counts)
        for context in contexts
    ]
    return {"vaults": vaults}


@router.get("/dashboard")
async def get_dashboard_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Return authoritative dashboard summary data for accessible vaults."""
    contexts = _get_accessible_vault_contexts(db, current_user)
    document_aggregates, member_counts, total_bytes, pending_tasks, participant_ids = (
        _build_vault_dashboard_aggregates(db, contexts)
    )

    vaults = [
        _serialize_accessible_vault(context, document_aggregates, member_counts)
        for context in contexts
    ]

    recent_activity = []
    if contexts:
        vault_ids = [context["vault"].id for context in contexts]
        vault_names = {str(context["vault"].id): context["vault"].name for context in contexts}
        recent_documents = (
            db.query(Document)
            .filter(Document.vault_id.in_(vault_ids))
            .order_by(Document.created_at.desc())
            .limit(15)
            .all()
        )

        user_ids = {document.user_id for document in recent_documents}
        user_names = {
            str(user.id): (user.name or user.email or "Unknown")
            for user in db.query(User).filter(User.id.in_(user_ids)).all()
        } if user_ids else {}

        for document in recent_documents:
            activity_type, description = _map_activity_metadata(document)
            recent_activity.append(
                {
                    "id": str(document.id),
                    "type": activity_type,
                    "title": document.title or "Untitled",
                    "description": description,
                    "vault_name": vault_names.get(str(document.vault_id), "Vault"),
                    "vault_id": str(document.vault_id),
                    "timestamp": document.created_at.isoformat()
                    if document.created_at
                    else None,
                    "user": user_names.get(str(document.user_id), "Unknown"),
                }
            )

    return {
        "vaults": vaults,
        "stats": {
            "total_vaults": len(vaults),
            "total_documents": sum(vault["document_count"] for vault in vaults),
            "storage_used_mb": round(total_bytes / (1024 * 1024), 2),
            "active_members": len(participant_ids),
            "pending_tasks": int(pending_tasks),
            "contradictions": 0,
        },
        "recent_activity": recent_activity,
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

@router.put("/{vault_id}")
async def update_vault(
    vault_id: UUID,
    vault_data: VaultUpdate,  # ✅ SECURITY: Use Pydantic validation
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a vault with input validation."""
    vault = require_vault_owner(db, vault_id, current_user.id)

    # Update only provided fields
    if vault_data.name is not None:
        vault.name = vault_data.name
    if vault_data.description is not None:
        vault.description = vault_data.description
    if vault_data.is_shared is not None:
        vault.is_shared = vault_data.is_shared

    db.commit()
    db.refresh(vault)

    return {
        "id": str(vault.id),
        "name": vault.name,
        "description": vault.description,
        "is_shared": vault.is_shared,
        "updated_at": vault.updated_at.isoformat() if hasattr(vault, 'updated_at') and vault.updated_at else None
    }


@router.delete("/{vault_id}")
async def delete_vault(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a vault and all its contents (requires ownership)."""
    vault = require_vault_owner(db, vault_id, current_user.id)

    db.delete(vault)
    db.commit()

    return {"message": "Vault deleted successfully", "vault_id": str(vault_id)}
