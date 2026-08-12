from sqlalchemy import Column, String, DateTime, Boolean, Enum as SQLEnum, JSON, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
import uuid
from datetime import datetime
import enum
from app.core.database import Base
from app.core.crypto import decrypt_json, decrypt_text, encrypt_json, encrypt_text


class PlanType(enum.Enum):
    FREE = "free"
    PRO = "pro"
    TEAM = "team"


class UserRole(enum.Enum):
    OWNER = "owner"
    EDITOR = "editor"
    VIEWER = "viewer"


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    name = Column(String(255))
    plan = Column(SQLEnum(PlanType), default=PlanType.FREE)
    is_active = Column(Boolean, default=True)
    is_verified = Column(Boolean, default=False)
    avatar_url = Column(String(500), nullable=True)
    gmail_credentials_encrypted = Column(Text, nullable=True)
    gmail_token_encrypted = Column(Text, nullable=True)
    gmail_connected = Column(Boolean, default=False)
    stripe_customer_id = Column(String(255), nullable=True, index=True)
    stripe_subscription_id = Column(String(255), nullable=True)
    reset_token = Column(String(255), nullable=True, index=True)
    reset_token_expires = Column(DateTime, nullable=True)

    # Email verification fields
    email_verification_token = Column(String(255), nullable=True, index=True)
    email_verification_token_expires = Column(DateTime, nullable=True)
    email_verified_at = Column(DateTime, nullable=True)

    # 2FA/TOTP fields
    totp_secret_encrypted = Column(Text, nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)
    backup_codes = Column(JSON, nullable=True)  # List of hashed backup codes
    totp_enabled_at = Column(DateTime, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    vaults = relationship("Vault", back_populates="user", cascade="all, delete-orphan")
    documents = relationship(
        "Document", back_populates="user", cascade="all, delete-orphan"
    )
    chat_sessions = relationship(
        "ChatSession", back_populates="user", cascade="all, delete-orphan"
    )

    @property
    def gmail_credentials(self):
        return decrypt_json(self.gmail_credentials_encrypted)

    @gmail_credentials.setter
    def gmail_credentials(self, value):
        self.gmail_credentials_encrypted = encrypt_json(value)

    @property
    def gmail_token(self):
        return decrypt_json(self.gmail_token_encrypted)

    @gmail_token.setter
    def gmail_token(self, value):
        self.gmail_token_encrypted = encrypt_json(value)

    @property
    def totp_secret(self):
        return decrypt_text(self.totp_secret_encrypted)

    @totp_secret.setter
    def totp_secret(self, value):
        self.totp_secret_encrypted = encrypt_text(value)
