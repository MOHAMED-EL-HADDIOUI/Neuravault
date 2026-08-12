"""
Two-Factor Authentication (2FA) Service
Implements TOTP-based 2FA with backup codes
"""

import pyotp
import qrcode
import io
import base64
import secrets
import hashlib
from datetime import datetime
from typing import List, Tuple, Optional
from sqlalchemy.orm import Session

from app.models.user import User


class TwoFactorService:
    """Service for managing two-factor authentication"""

    @staticmethod
    def normalize_code(code: str) -> str:
        return code.strip().upper()

    @staticmethod
    def generate_secret() -> str:
        """Generate a new TOTP secret"""
        return pyotp.random_base32()

    @staticmethod
    def generate_qr_code(user_email: str, secret: str) -> str:
        """
        Generate QR code for TOTP setup
        Returns base64-encoded PNG image
        """
        # Create provisioning URI
        totp = pyotp.TOTP(secret)
        provisioning_uri = totp.provisioning_uri(
            name=user_email,
            issuer_name="Neuravault"
        )

        # Generate QR code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(provisioning_uri)
        qr.make(fit=True)

        # Convert to image
        img = qr.make_image(fill_color="black", back_color="white")

        # Convert to base64
        buffer = io.BytesIO()
        img.save(buffer, format="PNG")
        buffer.seek(0)
        img_base64 = base64.b64encode(buffer.getvalue()).decode()

        return f"data:image/png;base64,{img_base64}"

    @staticmethod
    def verify_totp(secret: str, code: str, window: int = 1) -> bool:
        """
        Verify TOTP code
        window: number of time steps to check before/after current time
        """
        totp = pyotp.TOTP(secret)
        return totp.verify(code, valid_window=window)

    @staticmethod
    def generate_backup_codes(count: int = 10) -> List[str]:
        """
        Generate backup codes for account recovery
        Returns list of unhashed codes (show to user once)
        """
        codes = []
        for _ in range(count):
            # Generate 8-character alphanumeric code
            code = secrets.token_hex(4).upper()
            codes.append(code)
        return codes

    @staticmethod
    def hash_backup_code(code: str) -> str:
        """Hash a backup code for storage"""
        normalized_code = TwoFactorService.normalize_code(code)
        return hashlib.sha256(normalized_code.encode()).hexdigest()

    @staticmethod
    def verify_backup_code(code: str, hashed_codes: List[str]) -> bool:
        """Verify a backup code against stored hashes"""
        code_hash = TwoFactorService.hash_backup_code(code)
        return code_hash in hashed_codes

    @staticmethod
    def setup_2fa(db: Session, user: User) -> Tuple[str, str, List[str]]:
        """
        Initialize 2FA setup for a user
        Returns: (secret, qr_code_data_uri, backup_codes)
        """
        # Generate secret
        secret = TwoFactorService.generate_secret()

        # Generate QR code
        qr_code = TwoFactorService.generate_qr_code(user.email, secret)

        # Generate backup codes
        backup_codes = TwoFactorService.generate_backup_codes()

        # Store secret (but don't enable yet - user must verify first)
        user.totp_secret = secret

        # Hash and store backup codes
        hashed_codes = [TwoFactorService.hash_backup_code(code) for code in backup_codes]
        user.backup_codes = hashed_codes

        db.commit()

        return secret, qr_code, backup_codes

    @staticmethod
    def enable_2fa(db: Session, user: User, verification_code: str) -> bool:
        """
        Enable 2FA after user verifies they can generate codes
        Returns True if verification successful
        """
        if not user.totp_secret:
            return False

        # Verify the code
        if not TwoFactorService.verify_totp(user.totp_secret, verification_code):
            return False

        # Enable 2FA
        user.totp_enabled = True
        user.totp_enabled_at = datetime.utcnow()
        db.commit()

        return True

    @staticmethod
    def disable_2fa(db: Session, user: User) -> None:
        """Disable 2FA for a user"""
        user.totp_enabled = False
        user.totp_secret = None
        user.backup_codes = None
        user.totp_enabled_at = None
        db.commit()

    @staticmethod
    def verify_2fa_code(user: User, code: str) -> bool:
        """
        Verify 2FA code (TOTP or backup code)
        Returns True if valid
        """
        if not user.totp_enabled or not user.totp_secret:
            return False

        # Try TOTP first
        if TwoFactorService.verify_totp(user.totp_secret, code):
            return True

        # Try backup codes
        if user.backup_codes and TwoFactorService.verify_backup_code(code, user.backup_codes):
            return True

        return False

    @staticmethod
    def consume_code(db: Session, user: User, code: Optional[str]) -> bool:
        """
        Validate a TOTP or backup code and consume backup codes on success.
        """
        if not code or not user.totp_enabled or not user.totp_secret:
            return False

        normalized_code = TwoFactorService.normalize_code(code)

        if TwoFactorService.verify_totp(user.totp_secret, normalized_code):
            return True

        return TwoFactorService.use_backup_code(db, user, normalized_code)

    @staticmethod
    def use_backup_code(db: Session, user: User, code: str) -> bool:
        """
        Use a backup code (removes it after use)
        Returns True if code was valid and removed
        """
        if not user.backup_codes:
            return False

        code_hash = TwoFactorService.hash_backup_code(code)

        if code_hash in user.backup_codes:
            # Reassign the list so SQLAlchemy reliably persists the JSON change.
            user.backup_codes = [
                stored_code for stored_code in user.backup_codes if stored_code != code_hash
            ]
            db.commit()
            return True

        return False

    @staticmethod
    def regenerate_backup_codes(db: Session, user: User) -> List[str]:
        """
        Regenerate backup codes for a user
        Returns new unhashed codes
        """
        backup_codes = TwoFactorService.generate_backup_codes()
        hashed_codes = [TwoFactorService.hash_backup_code(code) for code in backup_codes]
        user.backup_codes = hashed_codes
        db.commit()
        return backup_codes
