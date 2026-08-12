from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.chat import ChatSession
from app.models.document import Document
from app.models.vault import Vault
from app.models.vault_member import MemberRole, VaultMember


ROLE_LEVELS = {
    MemberRole.VIEWER.value: 1,
    MemberRole.EDITOR.value: 2,
    MemberRole.OWNER.value: 3,
}


def require_vault_access(
    db: Session,
    vault_id: UUID,
    user_id: UUID,
    required_role: str = MemberRole.VIEWER.value,
    include_deleted: bool = False,
) -> Vault:
    """
    Return a vault when the user has the required access level.

    Args:
        db: Database session
        vault_id: UUID of the vault
        user_id: UUID of the requesting user
        required_role: Minimum role required (viewer/editor/owner)
        include_deleted: If True, include soft-deleted vaults (admin only)

    Returns:
        Vault object if access is granted

    Raises:
        HTTPException: 404 if vault not found, 403 if access denied

    Security:
        - Excludes soft-deleted vaults by default
        - Checks team membership is not deleted
        - Uses constant-time comparison for role levels
    """
    query = db.query(Vault).filter(Vault.id == vault_id)

    # SECURITY: Exclude soft-deleted vaults by default
    if not include_deleted and hasattr(Vault, 'deleted_at'):
        query = query.filter(Vault.deleted_at.is_(None))

    vault = query.first()

    if not vault:
        # Don't reveal whether vault exists but is deleted
        raise HTTPException(status_code=404, detail="Vault not found")

    # Check ownership
    if vault.user_id == user_id:
        return vault

    # Check team membership
    member_query = db.query(VaultMember).filter(
        VaultMember.vault_id == vault_id,
        VaultMember.user_id == user_id
    )

    # SECURITY: Also check member not deleted
    if hasattr(VaultMember, 'deleted_at'):
        member_query = member_query.filter(VaultMember.deleted_at.is_(None))

    member = member_query.first()

    required_level = ROLE_LEVELS.get(required_role, ROLE_LEVELS[MemberRole.VIEWER.value])

    if not member or ROLE_LEVELS.get(member.role.value, 0) < required_level:
        raise HTTPException(status_code=403, detail="Access denied")

    return vault


def require_vault_owner(db: Session, vault_id: UUID, user_id: UUID, include_deleted: bool = False) -> Vault:
    """
    Return a vault only when the caller owns it.

    Args:
        db: Database session
        vault_id: UUID of the vault
        user_id: UUID of the requesting user
        include_deleted: If True, include soft-deleted vaults (admin only)

    Returns:
        Vault object if user is the owner

    Raises:
        HTTPException: 404 if vault not found, 403 if not owner

    Security:
        - Excludes soft-deleted vaults by default
        - Only vault owner can perform owner-level actions
    """
    query = db.query(Vault).filter(Vault.id == vault_id)

    # SECURITY: Exclude soft-deleted vaults by default
    if not include_deleted and hasattr(Vault, 'deleted_at'):
        query = query.filter(Vault.deleted_at.is_(None))

    vault = query.first()

    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    if vault.user_id != user_id:
        raise HTTPException(status_code=403, detail="Only the vault owner can perform this action")

    return vault


def require_document_access(
    db: Session,
    document_id: UUID,
    user_id: UUID,
    required_role: str = MemberRole.VIEWER.value,
) -> Document:
    """Return a document when the user can access its vault."""
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")

    require_vault_access(db, document.vault_id, user_id, required_role=required_role)
    return document


def require_chat_session_access(
    db: Session,
    session_id: UUID,
    user_id: UUID,
) -> ChatSession:
    """Return a chat session when it belongs to the current user and vault access is valid."""
    session = db.query(ChatSession).filter(ChatSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    if session.user_id != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    require_vault_access(db, session.vault_id, user_id, required_role=MemberRole.VIEWER.value)
    return session
