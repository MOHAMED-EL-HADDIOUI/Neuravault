from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Dict, Any
from uuid import UUID

from app.core.database import get_db
from app.models.user import User
from app.models.vault import Vault
from app.models.document import Document, DocumentStatus
from app.models.chunk import Chunk
from app.models.vault_member import VaultMember, MemberRole
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/team", tags=["team"])


@router.get("/vault/{vault_id}/graph")
async def get_team_knowledge_graph(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get the knowledge graph for a shared vault, showing contributions from all team members.
    """
    # Verify access
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    has_access = (
        vault.user_id == current_user.id
        or db.query(VaultMember)
        .filter(
            VaultMember.vault_id == vault_id, VaultMember.user_id == current_user.id
        )
        .first()
        is not None
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    # Get all vault members
    members = db.query(VaultMember).filter(VaultMember.vault_id == vault_id).all()

    member_ids = [vault.user_id] + [m.user_id for m in members]

    # Get all documents with author info
    documents = (
        db.query(Document)
        .filter(Document.vault_id == vault_id, Document.status == DocumentStatus.READY)
        .all()
    )

    # Build document nodes with author info
    doc_nodes = []
    user_stats = {}

    for doc in documents:
        author = db.query(User).filter(User.id == doc.user_id).first()
        user_name = author.name if author else "Unknown"
        doc_nodes.append(
            {
                "id": str(doc.id),
                "title": doc.title or "Untitled",
                "source_type": doc.source_type.value
                if hasattr(doc.source_type, "value")
                else str(doc.source_type),
                "author_id": str(doc.user_id),
                "author_name": user_name,
                "word_count": doc.word_count or 0,
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
            }
        )

        # Track user stats
        if str(doc.user_id) not in user_stats:
            user_stats[str(doc.user_id)] = {
                "user_id": str(doc.user_id),
                "name": user_name,
                "document_count": 0,
                "total_words": 0,
            }
        user_stats[str(doc.user_id)]["document_count"] += 1
        user_stats[str(doc.user_id)]["total_words"] += doc.word_count or 0

    # Add owner to stats if not already
    owner = db.query(User).filter(User.id == vault.user_id).first()
    if vault.user_id not in user_stats and owner:
        user_stats[str(vault.user_id)] = {
            "user_id": str(vault.user_id),
            "name": owner.name or "Owner",
            "document_count": 0,
            "total_words": 0,
        }

    # Calculate contribution percentages
    total_docs = len(documents) or 1
    for uid, stats in user_stats.items():
        stats["contribution_percentage"] = round(
            (stats["document_count"] / total_docs) * 100, 1
        )

    return {
        "vault_id": str(vault_id),
        "vault_name": vault.name,
        "nodes": doc_nodes,
        "links": [],  # Reuse the existing knowledge graph links
        "members": list(user_stats.values()),
        "stats": {
            "total_documents": len(documents),
            "total_words": sum(d.word_count or 0 for d in documents),
            "total_members": len(member_ids),
            "source_breakdown": _get_source_breakdown(documents),
        },
    }


def _get_source_breakdown(documents: List[Document]) -> Dict[str, int]:
    """Get document count by source type."""
    breakdown = {}
    for doc in documents:
        source = (
            doc.source_type.value
            if hasattr(doc.source_type, "value")
            else str(doc.source_type)
        )
        breakdown[source] = breakdown.get(source, 0) + 1
    return breakdown


@router.get("/vault/{vault_id}/activity")
async def get_team_activity(
    vault_id: UUID,
    days: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get team activity feed for a vault over the past N days.
    """
    from datetime import datetime, timedelta

    # Verify access
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    has_access = (
        vault.user_id == current_user.id
        or db.query(VaultMember)
        .filter(
            VaultMember.vault_id == vault_id, VaultMember.user_id == current_user.id
        )
        .first()
        is not None
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    cutoff = datetime.utcnow() - timedelta(days=days)

    # Get documents added in the period
    documents = (
        db.query(Document)
        .filter(Document.vault_id == vault_id, Document.created_at >= cutoff)
        .order_by(Document.created_at.desc())
        .all()
    )

    # Group by user
    activity_by_user = {}

    for doc in documents:
        author = db.query(User).filter(User.id == doc.user_id).first()
        user_name = author.name if author else "Unknown"
        user_id = str(doc.user_id)

        if user_id not in activity_by_user:
            activity_by_user[user_id] = {
                "user_id": user_id,
                "user_name": user_name,
                "documents_added": 0,
                "documents": [],
            }

        activity_by_user[user_id]["documents_added"] += 1
        activity_by_user[user_id]["documents"].append(
            {
                "id": str(doc.id),
                "title": doc.title or "Untitled",
                "source_type": doc.source_type.value
                if hasattr(doc.source_type, "value")
                else str(doc.source_type),
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
            }
        )

    return {
        "vault_id": str(vault_id),
        "period_days": days,
        "total_documents": len(documents),
        "active_members": len(activity_by_user),
        "activity": list(activity_by_user.values()),
    }


@router.get("/vault/{vault_id}/leaderboard")
async def get_team_leaderboard(
    vault_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get team contribution leaderboard.
    """
    # Verify access
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    has_access = (
        vault.user_id == current_user.id
        or db.query(VaultMember)
        .filter(
            VaultMember.vault_id == vault_id, VaultMember.user_id == current_user.id
        )
        .first()
        is not None
    )

    if not has_access:
        raise HTTPException(status_code=403, detail="Access denied")

    # Get all vault members with their stats
    members = []

    # Add owner
    owner = db.query(User).filter(User.id == vault.user_id).first()
    owner_docs = (
        db.query(Document)
        .filter(
            Document.vault_id == vault_id,
            Document.user_id == vault.user_id,
            Document.status == DocumentStatus.READY,
        )
        .all()
    )
    members.append(
        {
            "user_id": str(vault.user_id),
            "name": owner.name if owner else "Owner",
            "role": "owner",
            "document_count": len(owner_docs),
            "total_words": sum(d.word_count or 0 for d in owner_docs),
        }
    )

    # Add members
    vault_members = db.query(VaultMember).filter(VaultMember.vault_id == vault_id).all()

    for member in vault_members:
        user = db.query(User).filter(User.id == member.user_id).first()
        user_docs = (
            db.query(Document)
            .filter(
                Document.vault_id == vault_id,
                Document.user_id == member.user_id,
                Document.status == DocumentStatus.READY,
            )
            .all()
        )
        members.append(
            {
                "user_id": str(member.user_id),
                "name": user.name if user else "Unknown",
                "role": member.role.value,
                "document_count": len(user_docs),
                "total_words": sum(d.word_count or 0 for d in user_docs),
            }
        )

    # Sort by document count
    members.sort(key=lambda x: x["document_count"], reverse=True)

    # Add rank
    for i, member in enumerate(members):
        member["rank"] = i + 1

    return {"vault_id": str(vault_id), "leaderboard": members}
