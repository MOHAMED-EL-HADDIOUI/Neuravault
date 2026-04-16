"""
Web Clip API with Security Hardening

Allows users to save web pages directly from their browser to their vault.
Security measures:
- URL validation for SSRF prevention
- Request timeout and size limits
- HTML sanitization
- Rate limiting
"""
from fastapi import APIRouter, Depends, HTTPException, Body, Query
from sqlalchemy.orm import Session
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, HttpUrl, Field
from uuid import UUID
import httpx
from bs4 import BeautifulSoup
from datetime import datetime

from ...core.database import get_db
from ...core.config import settings
from ...models.user import User
from ...models.document import Document, SourceType, DocumentStatus
from ...api.v1.auth import get_current_user
from app.core.security import validate_url, sanitize_html

router = APIRouter(prefix="/webclip", tags=["webclip"])

# Security constants
MAX_CONTENT_SIZE = 500 * 1024  # 500KB
REQUEST_TIMEOUT = 30.0


class WebClipCreate(BaseModel):
    """Validated web clip request model."""
    url: str = Field(..., min_length=1, max_length=2000)
    vault_id: UUID
    title: Optional[str] = Field(None, max_length=500)
    selected_text: Optional[str] = Field(None, max_length=10000)
    tags: Optional[List[str]] = Field(None, max_items=20)
    notes: Optional[str] = Field(None, max_length=2000)
    is_full_page: bool = True


class WebClipResponse(BaseModel):
    """Response model for web clip creation."""
    id: str
    url: str
    title: str
    status: str
    message: str


async def extract_webpage_content(
    url: str, 
    selected_text: Optional[str] = None,
    is_full_page: bool = True
) -> Dict[str, Any]:
    """
    Extract content from a webpage with security controls.
    
    Security measures:
    - URL validation for SSRF prevention
    - Request timeout
    - Content size limits
    - HTML sanitization
    """
    # SECURITY: Validate URL before fetching
    validate_url(url)
    
    try:
        async with httpx.AsyncClient(
            timeout=REQUEST_TIMEOUT, 
            follow_redirects=True,
            headers={
                "User-Agent": "Neuravault/1.0 (Web Clip Bot; https://neuravault.app)"
            }
        ) as client:
            response = await client.get(url)
            response.raise_for_status()
            
            # SECURITY: Limit content size
            html = response.text[:MAX_CONTENT_SIZE]
            
            soup = BeautifulSoup(html, 'lxml')  # Use lxml for faster parsing

            # Remove script and style elements for security
            for script in soup(["script", "style", "nav", "footer", "header", "aside"]):
                script.decompose()

            # Extract title
            title_tag = soup.find('title')
            title_text = title_tag.get_text(strip=True) if title_tag else url
            
            # SECURITY: Sanitize title
            title_text = sanitize_html(title_text)[:200]

            # Extract meta description
            description = ""
            meta_desc = soup.find('meta', attrs={'name': 'description'})
            if meta_desc and meta_desc.get('content'):
                description = sanitize_html(meta_desc.get('content', ''))[:500]
            else:
                meta_og = soup.find('meta', attrs={'property': 'og:description'})
                if meta_og and meta_og.get('content'):
                    description = sanitize_html(meta_og.get('content', ''))[:500]

            # Extract main content
            if selected_text:
                # Use user-selected text if provided
                content = sanitize_html(selected_text)[:10000]
            elif is_full_page:
                # Try to find main content area
                main = (
                    soup.find('article') or 
                    soup.find('main') or 
                    soup.find('div', class_=re.compile(r'content|article|post|entry', re.I)) or
                    soup.find('div', role='main')
                )
                if main:
                    content = main.get_text(separator='\n', strip=True)
                else:
                    content = soup.get_text(separator='\n', strip=True)
            else:
                content = ""

            # Clean up content
            lines = [line.strip() for line in content.split('\n') if line.strip()]
            content = '\n'.join(lines[:1000])  # Limit to ~1000 lines
            
            # SECURITY: Final sanitization
            content = sanitize_html(content)[:50000]  # 50KB max

            return {
                "title": title_text,
                "description": description,
                "content": content,
                "url": url,
                "scraped_at": datetime.utcnow().isoformat(),
            }

    except httpx.TimeoutException:
        raise HTTPException(status_code=504, detail="Request to URL timed out")
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502, 
            detail=f"Failed to fetch URL: HTTP {e.response.status_code}"
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Failed to fetch URL: {str(e)}")


@router.post("", response_model=WebClipResponse)
async def create_webclip(
    clip: WebClipCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Save a web page to the user's vault.
    
    Security measures:
    - URL validated for SSRF
    - Content sanitized
    - Rate limited
    """
    from ...api.deps import require_vault_access
    
    # Check vault access
    require_vault_access(db, clip.vault_id, current_user.id, required_role="editor")
    
    # SECURITY: Basic URL validation before extraction
    from urllib.parse import urlparse
    try:
        parsed = urlparse(clip.url)
        if not parsed.scheme or not parsed.netloc:
            raise HTTPException(status_code=400, detail="Invalid URL format")
        if parsed.scheme not in ('http', 'https'):
            raise HTTPException(status_code=400, detail="URL must use http or https")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid URL")
    
    # Extract content with security controls
    content_data = await extract_webpage_content(
        url=clip.url,
        selected_text=clip.selected_text,
        is_full_page=clip.is_full_page
    )
    
    # Determine title
    title = sanitize_html(clip.title)[:500] if clip.title else content_data["title"]
    
    # Sanitize tags
    sanitized_tags = None
    if clip.tags:
        sanitized_tags = [sanitize_html(tag)[:50] for tag in clip.tags[:20]]
    
    # Create document record
    document = Document(
        id=uuid.uuid4(),
        vault_id=clip.vault_id,
        user_id=current_user.id,
        title=title,
        source_type=SourceType.WEBCLIP,
        source_url=clip.url,
        raw_text=content_data["content"],
        status=DocumentStatus.PENDING,
        meta={
            "description": content_data.get("description", ""),
            "tags": sanitized_tags,
            "notes": sanitize_html(clip.notes)[:2000] if clip.notes else None,
            "scraped_at": content_data["scraped_at"],
            "is_full_page": clip.is_full_page,
        },
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    # Process document (in production, this should be a Celery task)
    from ...services.ingestion import IngestionService
    ingestion_service = IngestionService(db)
    await ingestion_service.process_document(document)
    
    return WebClipResponse(
        id=str(document.id),
        url=clip.url,
        title=title,
        status=document.status.value,
        message="Web clip saved successfully"
    )


@router.get("/preview")
async def preview_webclip(
    url: str = Query(..., min_length=1, max_length=2000),
    current_user: User = Depends(get_current_user),
):
    """
    Preview web clip content without saving.
    Useful for users to see extracted content before creating.
    """
    # SECURITY: URL format + SSRF blocklist validation (defense-in-depth).
    # Validates against the full blocklist (private IPs, cloud metadata,
    # localhost) at the endpoint level before extract_webpage_content().
    # extract_webpage_content() also calls validate_url() internally.
 from urllib.parse import urlparse
 try:
     parsed = urlparse(url)
     if not parsed.scheme or not parsed.netloc:
         raise HTTPException(status_code=400, detail="Invalid URL format")
     if parsed.scheme not in ("http", "https"):
         raise HTTPException(status_code=400, detail="URL must use http or https")
 except HTTPException:
     raise
 except Exception:
     raise HTTPException(status_code=400, detail="Invalid URL")

    # SSRF blocklist validation before fetching
    validate_url(url)

content_data = await extract_webpage_content(url=url, is_full_page=True)
    
    return {
        "title": content_data["title"],
        "description": content_data.get("description", ""),
        "content_preview": content_data["content"][:1000] + "..." if len(content_data["content"]) > 1000 else content_data["content"],
        "url": url,
        "content_length": len(content_data["content"]),
    }


# Import re for regex patterns
import re
import uuid
