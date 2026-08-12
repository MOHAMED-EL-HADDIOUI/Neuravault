import logging
from datetime import timedelta
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user
from app.core.config import settings
from app.core.database import get_db
from app.models.document import Document, DocumentStatus, SourceType
from app.models.user import User
from app.services import gmail as gmail_service
from app.services.auth import create_signed_state_token, decode_signed_state_token

router = APIRouter(prefix="/gmail", tags=["gmail"])
logger = logging.getLogger(__name__)

GMAIL_STATE_TOKEN_TYPE = "gmail_oauth_state"


class GmailIngestRequest(BaseModel):
    vault_id: UUID
    max_results: int = Field(default=10, ge=1, le=50)
    days_back: int = Field(default=30, ge=1, le=365)
    gmail_ids: List[str] = Field(default_factory=list)


@router.get("/connect")
def gmail_connect(
    current_user: User = Depends(get_current_user),
):
    """Get Gmail OAuth authorization URL."""
    if not settings.GOOGLE_CLIENT_ID:
        raise HTTPException(
            status_code=503,
            detail="Gmail integration is not configured. Set GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET.",
        )

    state_token = create_signed_state_token(
        subject=str(current_user.id),
        token_type=GMAIL_STATE_TOKEN_TYPE,
        expires_delta=timedelta(minutes=15),
    )
    url = gmail_service.get_authorization_url(state_token)
    return {"authorization_url": url}


@router.get("/callback")
async def gmail_callback(
    code: str = Query(...),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """OAuth callback handler for Gmail authentication."""
    if error:
        logger.warning(
            "gmail_oauth_callback_error",
            extra={"provider_error": error},
        )
        raise HTTPException(
            status_code=400,
            detail="Gmail authentication was cancelled or failed",
        )

    if not state:
        raise HTTPException(status_code=400, detail="Missing state parameter")

    state_payload = decode_signed_state_token(state, GMAIL_STATE_TOKEN_TYPE)
    if not state_payload or not state_payload.get("sub"):
        raise HTTPException(status_code=400, detail="Invalid or expired OAuth state")

    user = db.query(User).filter(User.id == UUID(state_payload["sub"])).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    token_data = await gmail_service.exchange_code_for_tokens(code)
    if not token_data:
        logger.warning(
            "gmail_oauth_token_exchange_failed",
            extra={"user_id": str(user.id)},
        )
        raise HTTPException(
            status_code=400,
            detail="Failed to complete Gmail authentication",
        )

    gmail_service.save_gmail_token(db, user, token_data)

    return {
        "status": "connected",
        "message": "Gmail account connected successfully",
        "email": user.email,
    }


@router.get("/status")
def gmail_status(
    current_user: User = Depends(get_current_user),
):
    """Get Gmail connection status."""
    return {
        "connected": current_user.gmail_connected,
        "email": current_user.email if current_user.gmail_connected else None,
    }


@router.post("/disconnect")
def gmail_disconnect(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Disconnect Gmail account."""
    gmail_service.disconnect_gmail(db, current_user)
    return {"status": "disconnected"}


@router.get("/emails")
async def gmail_fetch_emails(
    max_results: int = Query(20, ge=1, le=100),
    days_back: int = Query(30, ge=1, le=365),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Fetch emails from Gmail."""
    if not current_user.gmail_connected:
        raise HTTPException(status_code=400, detail="Gmail not connected")

    messages = await gmail_service.fetch_and_ingest_emails(
        db, current_user, max_results=max_results, days_back=days_back
    )
    return {"emails": messages, "total": len(messages)}


@router.post("/ingest")
async def gmail_ingest_emails(
    request: GmailIngestRequest = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ingest selected Gmail messages into a vault."""
    require_vault_access(
        db, request.vault_id, current_user.id, required_role="editor"
    )

    if not current_user.gmail_connected:
        raise HTTPException(status_code=400, detail="Gmail not connected")

    messages = await gmail_service.fetch_and_ingest_emails(
        db,
        current_user,
        max_results=request.max_results,
        days_back=request.days_back,
    )

    if request.gmail_ids:
        selected_ids = set(request.gmail_ids)
        messages = [message for message in messages if message["gmail_id"] in selected_ids]

    created_docs = []
    for msg in messages:
        doc = Document(
            vault_id=request.vault_id,
            user_id=current_user.id,
            title=f"Email: {msg['subject'][:100]}",
            source_type=SourceType.EMAIL,
            raw_text=msg["body"],
            language="en",
            word_count=len(msg["body"].split()),
            status=DocumentStatus.READY,
            meta={
                "gmail_id": msg["gmail_id"],
                "thread_id": msg["thread_id"],
                "from": msg["from"],
                "to": msg["to"],
                "date": msg["date"],
                "snippet": msg["snippet"],
            },
        )
        db.add(doc)
        created_docs.append(doc)

    db.commit()
    for doc in created_docs:
        db.refresh(doc)

    return {
        "status": "ingested",
        "documents_created": len(created_docs),
        "document_ids": [str(doc.id) for doc in created_docs],
    }
