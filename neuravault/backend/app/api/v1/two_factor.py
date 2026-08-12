"""
Two-Factor Authentication API Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field
from typing import List

from app.core.database import get_db
from app.models.user import User
from app.services.two_factor import TwoFactorService
from app.api.v1.auth import get_current_user
from app.core.errors import unauthorized_error, validation_error

router = APIRouter(prefix="/2fa", tags=["2fa"])


class Setup2FAResponse(BaseModel):
    qr_code: str
    secret: str
    backup_codes: List[str]


class Enable2FARequest(BaseModel):
    verification_code: str = Field(..., min_length=6, max_length=6)


class Verify2FARequest(BaseModel):
    code: str = Field(..., min_length=6, max_length=8)


class BackupCodesResponse(BaseModel):
    backup_codes: List[str]


@router.post("/setup", response_model=Setup2FAResponse)
async def setup_2fa(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Initialize 2FA setup for the current user.
    Returns QR code, secret, and backup codes.
    User must verify with a code before 2FA is enabled.
    """
    if current_user.totp_enabled:
        validation_error("2FA is already enabled for this account", {"error_code": "ERR_2FA_001"})

    secret, qr_code, backup_codes = TwoFactorService.setup_2fa(db, current_user)

    return Setup2FAResponse(
        qr_code=qr_code,
        secret=secret,
        backup_codes=backup_codes
    )


@router.post("/enable")
async def enable_2fa(
    request: Enable2FARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Enable 2FA after user verifies they can generate codes.
    Requires a valid TOTP code from the authenticator app.
    """
    if current_user.totp_enabled:
        validation_error("2FA is already enabled", {"error_code": "ERR_2FA_002"})

    if not current_user.totp_secret:
        validation_error("2FA setup not initialized. Call /setup first", {"error_code": "ERR_2FA_003"})

    success = TwoFactorService.enable_2fa(db, current_user, request.verification_code)

    if not success:
        unauthorized_error("Invalid verification code")

    return {"message": "2FA enabled successfully"}


@router.post("/disable")
async def disable_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Disable 2FA for the current user.
    Requires a valid 2FA code to confirm.
    """
    if not current_user.totp_enabled:
        validation_error("2FA is not enabled", {"error_code": "ERR_2FA_005"})

    # Verify code before disabling
    if not TwoFactorService.consume_code(db, current_user, request.code):
        unauthorized_error("Invalid 2FA code")

    TwoFactorService.disable_2fa(db, current_user)

    return {"message": "2FA disabled successfully"}


@router.post("/verify")
async def verify_2fa(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Verify a 2FA code (TOTP or backup code).
    Used during login flow.
    """
    if not current_user.totp_enabled:
        validation_error("2FA is not enabled for this account", {"error_code": "ERR_2FA_007"})

    is_valid = TwoFactorService.consume_code(db, current_user, request.code)

    if not is_valid:
        unauthorized_error("Invalid 2FA code")

    return {"message": "2FA code verified", "valid": True}


@router.post("/backup-codes/regenerate", response_model=BackupCodesResponse)
async def regenerate_backup_codes(
    request: Verify2FARequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Regenerate backup codes for the current user.
    Requires a valid 2FA code to confirm.
    Old backup codes will be invalidated.
    """
    if not current_user.totp_enabled:
        validation_error("2FA is not enabled", {"error_code": "ERR_2FA_009"})

    # Verify code before regenerating
    if not TwoFactorService.consume_code(db, current_user, request.code):
        unauthorized_error("Invalid 2FA code")

    backup_codes = TwoFactorService.regenerate_backup_codes(db, current_user)

    return BackupCodesResponse(backup_codes=backup_codes)


@router.get("/status")
async def get_2fa_status(current_user: User = Depends(get_current_user)):
    """
    Get 2FA status for the current user.
    """
    return {
        "enabled": current_user.totp_enabled,
        "enabled_at": current_user.totp_enabled_at.isoformat() if current_user.totp_enabled_at else None,
        "backup_codes_count": len(current_user.backup_codes) if current_user.backup_codes else 0
    }
