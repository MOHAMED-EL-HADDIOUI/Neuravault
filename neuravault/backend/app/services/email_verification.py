"""
Email Verification Service
Handles email verification token generation, validation, and email sending
"""

import hashlib
import logging
import secrets
from datetime import datetime, timedelta
from typing import Optional
from urllib.parse import urlencode, urlparse, urlunparse

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.user import User
from app.services.email_template import send_email

logger = logging.getLogger(__name__)


class EmailVerificationService:
    """Service for managing email verification"""

    TOKEN_EXPIRY_HOURS = 24

    @staticmethod
    def generate_verification_token() -> str:
        """Generate a secure verification token"""
        return secrets.token_urlsafe(32)

    @staticmethod
    def hash_token(token: str) -> str:
        """Hash a token for storage"""
        return hashlib.sha256(token.encode()).hexdigest()

    @staticmethod
    def create_verification_token(
        db: Session,
        user: User,
        *,
        commit: bool = True,
    ) -> str:
        """
        Create and store a verification token for a user
        Returns the unhashed token (send to user via email)
        """
        # Generate token
        token = EmailVerificationService.generate_verification_token()

        # Hash and store
        user.email_verification_token = EmailVerificationService.hash_token(token)
        user.email_verification_token_expires = datetime.utcnow() + timedelta(
            hours=EmailVerificationService.TOKEN_EXPIRY_HOURS
        )

        if commit:
            db.commit()

        return token

    @staticmethod
    def build_verification_url(token: str) -> str:
        """Build a safe frontend verification URL."""
        base_url = (settings.FRONTEND_URL or "").strip()
        parsed_base = urlparse(base_url)
        if parsed_base.scheme not in {"http", "https"} or not parsed_base.netloc:
            raise ValueError("FRONTEND_URL is not configured safely")

        base_path = parsed_base.path.rstrip("/")
        verification_path = f"{base_path}/verify-email" if base_path else "/verify-email"
        query = urlencode({"token": token})

        return urlunparse(
            parsed_base._replace(
                path=verification_path,
                params="",
                query=query,
                fragment="",
            )
        )

    @staticmethod
    def send_verification_email(user_email: str, token: str) -> bool:
        """
        Send verification email to user
        Returns True if email sent successfully
        """
        try:
            verification_url = EmailVerificationService.build_verification_url(token)
        except ValueError:
            logger.error("verification_email_frontend_url_invalid")
            return False

        subject = "Verify your Neuravault email"
        html_content = f"""
        <html>
            <body style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2 style="color: #3b82f6;">Welcome to Neuravault!</h2>
                <p>Thank you for signing up. Please verify your email address to activate your account.</p>
                <p>
                    <a href="{verification_url}"
                       style="display: inline-block; padding: 12px 24px; background-color: #3b82f6;
                              color: white; text-decoration: none; border-radius: 6px; font-weight: bold;">
                        Verify Email Address
                    </a>
                </p>
                <p style="color: #666; font-size: 14px;">
                    Or copy and paste this link into your browser:<br>
                    <a href="{verification_url}">{verification_url}</a>
                </p>
                <p style="color: #666; font-size: 14px;">
                    This link will expire in {EmailVerificationService.TOKEN_EXPIRY_HOURS} hours.
                </p>
                <p style="color: #666; font-size: 14px;">
                    If you didn't create an account with Neuravault, you can safely ignore this email.
                </p>
                <hr style="border: none; border-top: 1px solid #eee; margin: 20px 0;">
                <p style="color: #999; font-size: 12px;">
                    Neuravault - Your AI Knowledge OS
                </p>
            </body>
        </html>
        """

        text_content = f"""
        Welcome to Neuravault!

        Thank you for signing up. Please verify your email address to activate your account.

        Click the link below to verify your email:
        {verification_url}

        This link will expire in {EmailVerificationService.TOKEN_EXPIRY_HOURS} hours.

        If you didn't create an account with Neuravault, you can safely ignore this email.

        ---
        Neuravault - Your AI Knowledge OS
        """

        try:
            return send_email(
                to_email=user_email,
                subject=subject,
                html_content=html_content,
                text_content=text_content,
            )
        except Exception:
            logger.exception(
                "verification_email_send_exception",
                extra={"email": user_email},
            )
            return False

    @staticmethod
    def verify_email(db: Session, token: str) -> Optional[User]:
        """
        Verify email with token
        Returns user if successful, None if invalid/expired
        """
        # Hash the provided token
        token_hash = EmailVerificationService.hash_token(token)

        # Find user with this token
        user = db.query(User).filter(
            User.email_verification_token == token_hash
        ).first()

        if not user:
            return None

        # Check if token expired
        if (
            not user.email_verification_token_expires
            or user.email_verification_token_expires < datetime.utcnow()
        ):
            user.email_verification_token = None
            user.email_verification_token_expires = None
            db.commit()
            return None

        # Mark email as verified
        user.is_verified = True
        user.email_verified_at = datetime.utcnow()
        user.email_verification_token = None
        user.email_verification_token_expires = None

        db.commit()

        return user

    @staticmethod
    def resend_verification_email(db: Session, user: User) -> bool:
        """
        Resend verification email to user
        Returns True if email sent successfully
        """
        if user.is_verified:
            return False

        previous_token = user.email_verification_token
        previous_expiry = user.email_verification_token_expires

        # Generate new token
        token = EmailVerificationService.create_verification_token(
            db,
            user,
            commit=False,
        )

        # Send email
        if not EmailVerificationService.send_verification_email(user.email, token):
            user.email_verification_token = previous_token
            user.email_verification_token_expires = previous_expiry
            db.commit()
            return False

        db.commit()
        return True

    @staticmethod
    def is_verification_required(user: User) -> bool:
        """Check if user needs to verify email"""
        return not user.is_verified and user.email_verified_at is None
