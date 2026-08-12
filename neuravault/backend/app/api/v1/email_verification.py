"""
Email Verification API Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.core.database import get_db
from app.models.user import User
from app.services.email_verification import EmailVerificationService
from app.api.v1.auth import get_current_user
from app.core.errors import validation_error, not_found_error

router = APIRouter(prefix="/email-verification", tags=["email-verification"])


class VerifyEmailRequest(BaseModel):
    token: str


class ResendVerificationRequest(BaseModel):
    email: EmailStr


@router.post("/verify")
async def verify_email(
    request: VerifyEmailRequest,
    db: Session = Depends(get_db)
):
    """
    Verify user's email address with token.
    Token is sent via email after signup.
    """
    user = EmailVerificationService.verify_email(db, request.token)

    if not user:
        validation_error(
            "Invalid or expired verification token",
            {"error_code": "ERR_EMAIL_001"},
        )

    return {
        "message": "Email verified successfully",
        "email": user.email,
        "verified_at": user.email_verified_at.isoformat()
    }


@router.post("/resend")
async def resend_verification_email(
    request: ResendVerificationRequest,
    db: Session = Depends(get_db)
):
    """
    Resend verification email to user.
    Returns success even if email doesn't exist (prevent enumeration).
    """
    # Find user by email
    user = db.query(User).filter(User.email == request.email).first()

    if user and not user.is_verified:
        # Send verification email
        EmailVerificationService.resend_verification_email(db, user)

    # Always return success to prevent email enumeration
    return {
        "message": "If the email exists and is not verified, a verification email has been sent"
    }


@router.get("/status")
async def get_verification_status(
    current_user: User = Depends(get_current_user)
):
    """
    Get email verification status for current user.
    """
    return {
        "email": current_user.email,
        "is_verified": current_user.is_verified,
        "verified_at": current_user.email_verified_at.isoformat() if current_user.email_verified_at else None,
        "verification_required": EmailVerificationService.is_verification_required(current_user)
    }


@router.post("/send")
async def send_verification_email(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Send verification email to current user.
    Only works if email is not already verified.
    """
    if current_user.is_verified:
        validation_error(
            "Email is already verified",
            {"error_code": "ERR_EMAIL_002"},
        )

    success = EmailVerificationService.resend_verification_email(db, current_user)

    if not success:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to send verification email"
        )

    return {"message": "Verification email sent successfully"}
