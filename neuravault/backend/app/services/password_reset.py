"""
Password reset service for handling forgot password flow.

Flow:
1. User requests password reset with email
2. System generates secure token and sends email
3. User clicks link with token
4. User submits new password with token
5. System validates token and updates password
"""
import logging
import secrets
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.user import User
from .auth import hash_password


logger = logging.getLogger(__name__)


class PasswordResetService:
    """Service for handling password reset operations."""

    # Token expiry: 1 hour
    TOKEN_EXPIRY_HOURS = 1

    def __init__(self, db: Session):
        self.db = db

    def generate_reset_token(self, email: str) -> Optional[str]:
        """
        Generate a password reset token for a user.

        Args:
            email: User's email address

        Returns:
            Reset token if user exists, None otherwise

        Note: Always returns success to prevent email enumeration
        """
        user = self.db.query(User).filter(User.email == email).first()

        if not user:
            # Don't reveal that user doesn't exist (prevent enumeration)
            return None

        # Generate secure random token
        token = secrets.token_urlsafe(32)

        # Hash token before storing (don't store plain token)
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        # Store hashed token and expiry in user record
        user.reset_token = token_hash
        user.reset_token_expires = datetime.utcnow() + timedelta(hours=self.TOKEN_EXPIRY_HOURS)

        self.db.commit()

        return token

    def verify_reset_token(self, token: str) -> Optional[User]:
        """
        Verify a password reset token and return the user.

        Args:
            token: Reset token from email link

        Returns:
            User if token is valid, None otherwise
        """
        # Hash the provided token
        token_hash = hashlib.sha256(token.encode()).hexdigest()

        # Find user with matching token
        user = self.db.query(User).filter(
            User.reset_token == token_hash
        ).first()

        if not user:
            return None

        # Check if token has expired
        if user.reset_token_expires < datetime.utcnow():
            # Clear expired token
            user.reset_token = None
            user.reset_token_expires = None
            self.db.commit()
            return None

        return user

    def reset_password(self, token: str, new_password: str) -> bool:
        """
        Reset user password with a valid token.

        Args:
            token: Reset token from email link
            new_password: New password to set

        Returns:
            True if password was reset, False otherwise

        Raises:
            HTTPException: If token is invalid or expired
        """
        user = self.verify_reset_token(token)

        if not user:
            raise HTTPException(
                status_code=400,
                detail="Invalid or expired reset token"
            )

        # Update password
        user.hashed_password = hash_password(new_password)

        # Clear reset token
        user.reset_token = None
        user.reset_token_expires = None

        self.db.commit()

        return True

    def send_reset_email(self, email: str, token: str) -> bool:
        """
        Send password reset email to user.

        Args:
            email: User's email address
            token: Reset token to include in link

        Returns:
            True if email was sent successfully

        Note: In production, this should use a proper email service
        """
        request_id = secrets.token_urlsafe(8)

        # TODO: Implement actual email sending
        # For now, log only a request identifier. Do not log the reset token.
        logger.info(
            "password_reset_requested",
            extra={"email": email, "request_id": request_id},
        )

        # In production:
        # from .email_template import render_template
        # html = render_template('password_reset.html', {'reset_link': reset_link})
        # send_email(to=email, subject="Reset Your Password", html=html)

        return True
