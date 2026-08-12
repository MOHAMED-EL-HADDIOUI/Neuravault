"""
Audit logging service for tracking user actions.

Provides compliance-ready audit trail for:
- Document operations (create, update, delete)
- Vault operations
- User authentication
- Settings changes
- Team member changes
"""
from datetime import datetime
from typing import Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import Column, String, DateTime, JSON
from sqlalchemy.dialects.postgresql import UUID
import uuid

from app.core.database import Base
from app.core.logging import get_logger

logger = get_logger(__name__)


class AuditLog(Base):
    """Audit log model for tracking user actions."""

    __tablename__ = "audit_log"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(String(50), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(UUID(as_uuid=True), nullable=True)
    changes = Column(JSON, nullable=True)
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, nullable=False)


class AuditLogger:
    """Service for logging audit events."""

    @staticmethod
    def log(
        db: Session,
        action: str,
        entity_type: str,
        entity_id: Optional[str] = None,
        user_id: Optional[str] = None,
        changes: Optional[Dict[str, Any]] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> AuditLog:
        """
        Log an audit event.

        Args:
            db: Database session
            action: Action performed (create, update, delete, login, etc.)
            entity_type: Type of entity (document, vault, user, etc.)
            entity_id: ID of the entity
            user_id: ID of the user performing the action
            changes: Dictionary of changes made
            ip_address: IP address of the request
            user_agent: User agent string

        Returns:
            Created audit log entry
        """
        audit_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            changes=changes,
            ip_address=ip_address,
            user_agent=user_agent,
        )

        db.add(audit_entry)
        db.commit()
        db.refresh(audit_entry)

        logger.info(
            "audit_log_created",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
        )

        return audit_entry

    @staticmethod
    def log_document_created(
        db: Session,
        document_id: str,
        user_id: str,
        vault_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log document creation."""
        return AuditLogger.log(
            db=db,
            action="create",
            entity_type="document",
            entity_id=document_id,
            user_id=user_id,
            changes={"vault_id": vault_id},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_document_deleted(
        db: Session,
        document_id: str,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log document deletion."""
        return AuditLogger.log(
            db=db,
            action="delete",
            entity_type="document",
            entity_id=document_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_vault_created(
        db: Session,
        vault_id: str,
        user_id: str,
        vault_name: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log vault creation."""
        return AuditLogger.log(
            db=db,
            action="create",
            entity_type="vault",
            entity_id=vault_id,
            user_id=user_id,
            changes={"name": vault_name},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_vault_deleted(
        db: Session,
        vault_id: str,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log vault deletion."""
        return AuditLogger.log(
            db=db,
            action="delete",
            entity_type="vault",
            entity_id=vault_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_user_login(
        db: Session,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log user login."""
        return AuditLogger.log(
            db=db,
            action="login",
            entity_type="user",
            entity_id=user_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_user_logout(
        db: Session,
        user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log user logout."""
        return AuditLogger.log(
            db=db,
            action="logout",
            entity_type="user",
            entity_id=user_id,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_settings_changed(
        db: Session,
        user_id: str,
        changes: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log settings changes."""
        return AuditLogger.log(
            db=db,
            action="update",
            entity_type="settings",
            user_id=user_id,
            changes=changes,
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_member_added(
        db: Session,
        vault_id: str,
        added_user_id: str,
        by_user_id: str,
        role: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log team member addition."""
        return AuditLogger.log(
            db=db,
            action="member_added",
            entity_type="vault",
            entity_id=vault_id,
            user_id=by_user_id,
            changes={"added_user_id": added_user_id, "role": role},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    @staticmethod
    def log_member_removed(
        db: Session,
        vault_id: str,
        removed_user_id: str,
        by_user_id: str,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ):
        """Log team member removal."""
        return AuditLogger.log(
            db=db,
            action="member_removed",
            entity_type="vault",
            entity_id=vault_id,
            user_id=by_user_id,
            changes={"removed_user_id": removed_user_id},
            ip_address=ip_address,
            user_agent=user_agent,
        )


# Singleton instance
audit_logger = AuditLogger()
