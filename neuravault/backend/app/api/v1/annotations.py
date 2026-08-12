from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List, Optional
from uuid import UUID

from app.core.database import get_db
from app.models.user import User
from app.models.document import Document
from app.models.annotation import Annotation, AnnotationReaction
from app.models.vault_member import VaultMember
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/annotations", tags=["annotations"])


class AnnotationCreate(BaseModel):
    content: str
    chunk_id: Optional[str] = None
    start_offset: Optional[int] = None
    end_offset: Optional[int] = None
    selected_text: Optional[str] = None
    annotation_type: str = "comment"
    parent_id: Optional[str] = None


class AnnotationUpdate(BaseModel):
    content: str


class ReactionCreate(BaseModel):
    emoji: str


class AnnotationResponse(BaseModel):
    id: str
    document_id: str
    chunk_id: Optional[str]
    user_id: str
    user_name: Optional[str]
    user_email: str
    content: str
    start_offset: Optional[int]
    end_offset: Optional[int]
    selected_text: Optional[str]
    annotation_type: str
    parent_id: Optional[str]
    created_at: str
    updated_at: str
    replies: List[dict] = []
    reactions: List[dict] = []


def check_document_access(db: Session, document_id: UUID, user_id: UUID) -> bool:
    """Check if user has access to the document's vault."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return False

    # Owner or vault member has access
    if document.user_id == user_id:
        return True

    member = (
        db.query(VaultMember)
        .filter(
            VaultMember.vault_id == document.vault_id, VaultMember.user_id == user_id
        )
        .first()
    )

    return member is not None


def check_edit_access(db: Session, document_id: UUID, user_id: UUID) -> bool:
    """Check if user can edit annotations (must be editor or owner)."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        return False

    # Owner has edit access
    if document.user_id == user_id:
        return True

    # Check vault membership
    member = (
        db.query(VaultMember)
        .filter(
            VaultMember.vault_id == document.vault_id, VaultMember.user_id == user_id
        )
        .first()
    )

    if not member:
        return False

    return member.role.value in ["owner", "editor"]


@router.get("/document/{document_id}", response_model=List[AnnotationResponse])
async def get_document_annotations(
    document_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get all annotations for a document.
    """
    if not check_document_access(db, document_id, current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    # Get top-level annotations (no parent)
    annotations = (
        db.query(Annotation)
        .filter(Annotation.document_id == document_id, Annotation.parent_id.is_(None))
        .order_by(Annotation.created_at.desc())
        .all()
    )

    result = []
    for annotation in annotations:
        # Get user info
        user = db.query(User).filter(User.id == annotation.user_id).first()

        # Get replies
        replies = (
            db.query(Annotation)
            .filter(Annotation.parent_id == annotation.id)
            .order_by(Annotation.created_at.asc())
            .all()
        )

        reply_data = []
        for reply in replies:
            reply_user = db.query(User).filter(User.id == reply.user_id).first()
            reply_reactions = (
                db.query(AnnotationReaction)
                .filter(AnnotationReaction.annotation_id == reply.id)
                .all()
            )
            reply_data.append(
                {
                    "id": str(reply.id),
                    "user_id": str(reply.user_id),
                    "user_name": reply_user.name if reply_user else None,
                    "user_email": reply_user.email if reply_user else "",
                    "content": reply.content,
                    "created_at": reply.created_at.isoformat()
                    if reply.created_at
                    else None,
                    "reactions": [
                        {"emoji": r.emoji, "user_id": str(r.user_id)}
                        for r in reply_reactions
                    ],
                }
            )

        # Get reactions
        reactions = (
            db.query(AnnotationReaction)
            .filter(AnnotationReaction.annotation_id == annotation.id)
            .all()
        )

        result.append(
            AnnotationResponse(
                id=str(annotation.id),
                document_id=str(annotation.document_id),
                chunk_id=str(annotation.chunk_id) if annotation.chunk_id else None,
                user_id=str(annotation.user_id),
                user_name=user.name if user else None,
                user_email=user.email if user else "",
                content=annotation.content,
                start_offset=annotation.start_offset,
                end_offset=annotation.end_offset,
                selected_text=annotation.selected_text,
                annotation_type=annotation.annotation_type,
                parent_id=str(annotation.parent_id) if annotation.parent_id else None,
                created_at=annotation.created_at.isoformat()
                if annotation.created_at
                else None,
                updated_at=annotation.updated_at.isoformat()
                if annotation.updated_at
                else None,
                replies=reply_data,
                reactions=[
                    {"emoji": r.emoji, "user_id": str(r.user_id)} for r in reactions
                ],
            )
        )

    return result


@router.post("/document/{document_id}")
async def create_annotation(
    document_id: UUID,
    annotation_data: AnnotationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new annotation or reply on a document.
    """
    if not check_document_access(db, document_id, current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    document = db.query(Document).filter(Document.id == document_id).first()

    annotation = Annotation(
        document_id=document_id,
        user_id=current_user.id,
        content=annotation_data.content,
        chunk_id=UUID(annotation_data.chunk_id) if annotation_data.chunk_id else None,
        start_offset=annotation_data.start_offset,
        end_offset=annotation_data.end_offset,
        selected_text=annotation_data.selected_text,
        annotation_type=annotation_data.annotation_type,
        parent_id=UUID(annotation_data.parent_id)
        if annotation_data.parent_id
        else None,
    )

    db.add(annotation)
    db.commit()
    db.refresh(annotation)

    return {"id": str(annotation.id), "message": "Annotation created successfully"}


@router.put("/{annotation_id}")
async def update_annotation(
    annotation_id: UUID,
    annotation_data: AnnotationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update an annotation. Only the author can edit.
    Requires author ownership AND document access (IDOR protection).
    """
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()

    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    # SECURITY: IDOR protection — verify user has access to the document
    # before allowing any modification, regardless of authorship.
    # This prevents users from probing annotation IDs on documents they
    # cannot access.
    if not check_document_access(db, annotation.document_id, current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    if annotation.user_id != current_user.id:
        raise HTTPException(
            status_code=403, detail="Only the author can edit this annotation"
        )

    annotation.content = annotation_data.content
    db.commit()

    return {"message": "Annotation updated successfully"}


@router.delete("/{annotation_id}")
async def delete_annotation(
    annotation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Delete an annotation. Author or vault owner can delete.
    """
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()

    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    # Check if user is author
    is_author = annotation.user_id == current_user.id

    # Check if user is vault owner
    document = db.query(Document).filter(Document.id == annotation.document_id).first()
    is_vault_owner = document and document.user_id == current_user.id

    if not is_author and not is_vault_owner:
        raise HTTPException(status_code=403, detail="Permission denied")

    db.delete(annotation)
    db.commit()

    return {"message": "Annotation deleted successfully"}


@router.post("/{annotation_id}/reactions")
async def add_reaction(
    annotation_id: UUID,
    reaction_data: ReactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Add a reaction emoji to an annotation.

    Requires authentication AND document access (IDOR protection).
    """
    annotation = db.query(Annotation).filter(Annotation.id == annotation_id).first()
    if not annotation:
        raise HTTPException(status_code=404, detail="Annotation not found")

    # SECURITY: IDOR protection — verify user has access to the document
    # before allowing any reaction. Prevents reacting on annotations
    # belonging to documents the user cannot access.
    if not check_document_access(db, annotation.document_id, current_user.id):
        raise HTTPException(status_code=403, detail="Access denied")

    # Check if user already reacted with this emoji
    existing = (
        db.query(AnnotationReaction)
        .filter(
            AnnotationReaction.annotation_id == annotation_id,
            AnnotationReaction.user_id == current_user.id,
            AnnotationReaction.emoji == reaction_data.emoji,
        )
        .first()
    )

    if existing:
        # Remove the reaction (toggle)
        db.delete(existing)
        db.commit()
        return {"message": "Reaction removed", "action": "removed"}

    reaction = AnnotationReaction(
        annotation_id=annotation_id, user_id=current_user.id, emoji=reaction_data.emoji
    )
    db.add(reaction)
    db.commit()

    return {"message": "Reaction added", "action": "added"}
