import json
import base64
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.timeouts import create_async_client
from app.models.user import User

logger = logging.getLogger(__name__)


SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/gmail.modify",
]


def get_authorization_url(state: str) -> str:
    from urllib.parse import urlencode

    params = {
        "client_id": settings.GOOGLE_CLIENT_ID,
        "redirect_uri": settings.GOOGLE_REDIRECT_URI,
        "response_type": "code",
        "scope": " ".join(SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}"


async def exchange_code_for_tokens(code: str) -> Optional[Dict[str, Any]]:
    async with create_async_client(timeout="fast") as client:
        try:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "code": code,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "redirect_uri": settings.GOOGLE_REDIRECT_URI,
                    "grant_type": "authorization_code",
                },
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.warning("Gmail OAuth token exchange failed", extra={"error": str(e)})
    return None


async def refresh_access_token(refresh_token: str) -> Optional[Dict[str, Any]]:
    async with create_async_client(timeout="fast") as client:
        try:
            response = await client.post(
                "https://oauth2.googleapis.com/token",
                data={
                    "refresh_token": refresh_token,
                    "client_id": settings.GOOGLE_CLIENT_ID,
                    "client_secret": settings.GOOGLE_CLIENT_SECRET,
                    "grant_type": "refresh_token",
                },
            )
            if response.status_code == 200:
                return response.json()
        except Exception as e:
            logger.warning("Gmail OAuth token refresh failed", extra={"error": str(e)})
    return None


async def get_gmail_messages(
    access_token: str,
    max_results: int = 50,
    query: Optional[str] = None,
) -> List[Dict[str, Any]]:
    headers = {"Authorization": f"Bearer {access_token}"}
    params = {
        "maxResults": max_results,
        "q": query or "is:unread",
        "orderBy": "desc",
    }

    async with create_async_client(timeout="default") as client:
        try:
            list_resp = await client.get(
                "https://gmail.googleapis.com/gmail/v1/users/me/messages",
                headers=headers,
                params=params,
            )
            if list_resp.status_code != 200:
                return []
            messages = list_resp.json().get("messages", [])

            results = []
            for msg in messages[:20]:
                detail_resp = await client.get(
                    f"https://gmail.googleapis.com/gmail/v1/users/me/messages/{msg['id']}",
                    headers=headers,
                    params={"format": "full"},
                )
                if detail_resp.status_code == 200:
                    results.append(_parse_gmail_message(detail_resp.json()))
            return results
        except Exception as e:
            logger.error("Gmail fetch failed", extra={"error": str(e)})
            return []


def _parse_gmail_message(msg: Dict[str, Any]) -> Dict[str, Any]:
    headers = {h["name"]: h["value"] for h in msg.get("payload", {}).get("headers", [])}
    snippet = msg.get("snippet", "")
    date_str = headers.get("Date", "")
    subject = headers.get("Subject", "(No Subject)")
    sender = headers.get("From", "")
    recipient = headers.get("To", "")

    body_text = ""
    payload = msg.get("payload", {})
    if "parts" in payload:
        for part in payload["parts"]:
            if part.get("mimeType") == "text/plain":
                body_data = part.get("body", {}).get("data", "")
                if body_data:
                    body_text = base64.urlsafe_b64decode(body_data + "==").decode(
                        "utf-8", errors="replace"
                    )
                    break
    else:
        body_data = payload.get("body", {}).get("data", "")
        if body_data:
            body_text = base64.urlsafe_b64decode(body_data + "==").decode(
                "utf-8", errors="replace"
            )

    return {
        "gmail_id": msg["id"],
        "thread_id": msg.get("threadId", ""),
        "subject": subject,
        "from": sender,
        "to": recipient,
        "date": date_str,
        "snippet": snippet,
        "body": body_text[:5000],
        "label_ids": msg.get("labelIds", []),
    }


async def fetch_and_ingest_emails(
    db: Session,
    user: User,
    max_results: int = 20,
    days_back: int = 30,
) -> List[Dict[str, Any]]:
    token_data = user.gmail_token or {}
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")

    if not access_token:
        return []

    messages = await get_gmail_messages(
        access_token=access_token,
        max_results=max_results,
        query=f"after:{int((datetime.utcnow() - timedelta(days=days_back)).timestamp())}",
    )

    if not messages and refresh_token:
        new_token = await refresh_access_token(refresh_token)
        if new_token:
            update_gmail_token(db, user, new_token)
            messages = await get_gmail_messages(
                access_token=new_token.get("access_token", ""),
                max_results=max_results,
            )

    return messages


def save_gmail_credentials(
    db: Session, user: User, credentials: Dict[str, Any]
) -> None:
    """Save Gmail credentials from OAuth flow."""
    user.gmail_credentials = credentials
    user.gmail_connected = True
    db.commit()


def update_gmail_token(db: Session, user: User, token: Dict[str, Any]) -> None:
    """Update stored Gmail token (called during token refresh)."""
    existing_token = user.gmail_token or {}
    merged_token = {**existing_token, **token}
    if "refresh_token" not in token and existing_token.get("refresh_token"):
        merged_token["refresh_token"] = existing_token["refresh_token"]

    user.gmail_token = merged_token
    user.gmail_connected = True
    db.commit()


def save_gmail_token(db: Session, user: User, token: Dict[str, Any]) -> None:
    update_gmail_token(db, user, token)


def disconnect_gmail(db: Session, user: User) -> None:
    user.gmail_credentials = None
    user.gmail_token = None
    user.gmail_connected = False
    db.commit()
