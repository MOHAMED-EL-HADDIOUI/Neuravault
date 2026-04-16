from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException
from sqlalchemy.orm import Session

from ..models.chat import ChatSession
from ..models.document import Document
from ..models.vault import Vault
from ..models.vault_member import MemberRole, VaultMember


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
) -> Vault:
    """Return a vault when the user has the required access level."""
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
    if not vault:
        raise HTTPException(status_code=404, detail="Vault not found")

    if vault.user_id == user_id:
        return vault

    member = (
        db.query(VaultMember)
        .filter(VaultMember.vault_id == vault_id, VaultMember.user_id == user_id)
        .first()
    )
    required_level = ROLE_LEVELS.get(required_role, ROLE_LEVELS[MemberRole.VIEWER.value])

    if not member or ROLE_LEVELS.get(member.role.value, 0) < required_level:
        raise HTTPException(status_code=403, detail="Access denied")

    return vault


def require_vault_owner(db: Session, vault_id: UUID, user_id: UUID) -> Vault:
    """Return a vault only when the caller owns it."""
    vault = db.query(Vault).filter(Vault.id == vault_id).first()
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
