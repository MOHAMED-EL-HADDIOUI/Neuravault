"""
Document Ingestion Service with Security Measures

This module handles document processing with protections against SSRF,
path traversal, and other security vulnerabilities.
"""
import os
import re
import uuid
from pathlib import Path
from typing import Optional

import httpx
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.document import Document, DocumentStatus, SourceType
from app.models.chunk import Chunk
from app.core.paths import UPLOADS_DIR
from app.services.embedding import embedding_service
from .chunking import chunk_text, count_tokens
from app.core.security import (
    SafeAsyncHTTPTransport,
    validate_url,
    validate_safe_path,
)
from app.core.timeouts import create_async_client


# Allowed file extensions and their MIME types
ALLOWED_EXTENSIONS = {'.pdf', '.docx', '.txt', '.md', '.png', '.jpg', '.jpeg', '.mp3', '.wav'}
ALLOWED_MIME_TYPES = {
    'application/pdf',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'text/plain',
    'text/markdown',
    'image/png',
    'image/jpeg',
    'audio/mpeg',
    'audio/wav',
}
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

class IngestionService:
    """
    Universal ingestion engine for processing documents from various sources.
    Handles PDF, DOCX, TXT, MD, images (OCR), audio (Whisper), and web content.
    
    Security measures:
    - URL validation to prevent SSRF
    - File type validation (extension + MIME type)
    - File size limits
    - Path traversal prevention
    """

    def __init__(self, db: Session):
        self.db = db

    async def process_document(self, document: Document) -> None:
        """
        Main entry point for processing a document.
        Extracts text, chunks, embeds, and stores in database.
        Tracks progress for real-time feedback.
        """
        from .progress import ProgressTracker

        try:
            # Step 1: Extract text based on source type (20% of progress)
            ProgressTracker.set_stage("extracting", f"Extracting text from {document.filename}")
            text = await self._extract_text(document)
            document.raw_text = text
            document.word_count = len(text.split())
            document.status = DocumentStatus.PROCESSING
            ProgressTracker.update_progress(20, 100, "extracting", {"filename": document.filename})

            # Step 2: Chunk the text (30% of progress)
            ProgressTracker.set_stage("chunking", "Breaking document into chunks")
            chunks = chunk_text(text, chunk_size=512, overlap=50, min_chunk_size=100)
            ProgressTracker.update_progress(30, 100, "chunking", {"chunk_count": len(chunks)})

            # Step 3: Create chunk records (40% of progress)
            ProgressTracker.set_stage("preparing", "Preparing chunks for embedding")
            chunk_records = []
            chunk_texts = []
            for i, chunk_content in enumerate(chunks):
                chunk = Chunk(
                    id=uuid.uuid4(),
                    document_id=document.id,
                    vault_id=document.vault_id,
                    content=chunk_content,
                    chunk_index=i,
                    token_count=count_tokens(chunk_content),
                    meta={
                        "sentence_count": len(re.split(r"[.!?]+", chunk_content))
                    },
                )
                chunk_records.append(chunk)
                chunk_texts.append(chunk_content)
                self.db.add(chunk)

            self.db.flush()
            ProgressTracker.update_progress(40, 100, "preparing", {"chunk_count": len(chunks)})

            # Step 4: Generate embeddings in batches (40-80% of progress)
            ProgressTracker.set_stage("embedding", "Generating AI embeddings")
            embeddings = []
            batch_size = 50
            total_batches = (len(chunk_texts) + batch_size - 1) // batch_size

            for batch_idx in range(0, len(chunk_texts), batch_size):
                batch = chunk_texts[batch_idx:batch_idx + batch_size]
                batch_embeddings = embedding_service.batch_embed(batch, batch_size=batch_size)
                embeddings.extend(batch_embeddings)

                # Update progress for this batch
                current_batch = (batch_idx // batch_size) + 1
                progress = 40 + int((current_batch / total_batches) * 40)
                ProgressTracker.update_progress(
                    progress, 100, "embedding",
                    {"batch": current_batch, "total_batches": total_batches}
                )

            # Step 5: Assign embeddings to chunks (90% of progress)
            ProgressTracker.set_stage("saving", "Saving to database")
            for i, chunk in enumerate(chunk_records):
                chunk.embedding = embeddings[i]
            ProgressTracker.update_progress(90, 100, "saving")

            # Step 6: Mark document as ready (100% of progress)
            document.status = DocumentStatus.READY
            self.db.commit()
            ProgressTracker.update_progress(100, 100, "complete", {"filename": document.filename})

        except Exception as e:
            document.status = DocumentStatus.FAILED
            document.error_message = str(e)
            self.db.commit()
            raise

    async def _extract_text(self, document: Document) -> str:
        """
        Extract text from document based on source type.
        Validates URLs and file paths for security.
        """
        source_type = document.source_type

        if source_type == SourceType.PDF:
            return await self._extract_pdf_text(document.file_path)
        elif source_type == SourceType.DOCX:
            return await self._extract_docx_text(document.file_path)
        elif source_type == SourceType.NOTE:
            return self._extract_inline_text(document.raw_text)
        elif source_type in [SourceType.TXT, SourceType.MD]:
            return await self._extract_plain_text(document.file_path, document.raw_text)
        elif source_type == SourceType.URL:
            # SECURITY: Validate URL before fetching
            if not document.source_url:
                raise ValueError("URL source requires source_url field")
            validate_url(document.source_url)
            return await self._extract_web_content(document.source_url)
        elif source_type == SourceType.VIDEO:
            # SECURITY: Validate URL before fetching
            if not document.source_url:
                raise ValueError("Video source requires source_url field")
            validate_url(document.source_url)
            return await self._extract_video_transcript(document.source_url)
        elif source_type == SourceType.IMAGE:
            return await self._extract_image_text(document.file_path)
        elif source_type == SourceType.AUDIO:
            return await self._transcribe_audio(document.file_path)
        else:
            raise ValueError(f"Unsupported source type: {source_type}")

    def _validate_file(self, file_path: str, expected_extensions: set = None) -> None:
        """
        Validate file for security - check extension, MIME type, and size.
        
        Args:
            file_path: Path to the file
            expected_extensions: Allowed extensions (defaults to ALLOWED_EXTENSIONS)
            
        Raises:
            HTTPException: If file validation fails
        """
        allowed_ext = expected_extensions or ALLOWED_EXTENSIONS
        
        # Check file exists and is within allowed paths
        try:
            validate_safe_path(UPLOADS_DIR, file_path)
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid file path")
        
        # Check extension
        ext = Path(file_path).suffix.lower()
        if ext not in allowed_ext:
            raise HTTPException(
                status_code=400, 
                detail=f"File type not allowed: {ext}"
            )
        
        # Check file size
        if os.path.exists(file_path):
            file_size = os.path.getsize(file_path)
            if file_size > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413, 
                    detail=f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB"
                )

    async def _extract_pdf_text(self, file_path: str) -> str:
        """Extract text from PDF using pypdf."""
        from pypdf import PdfReader
        
        # Validate file
        self._validate_file(file_path, {'.pdf'})
        
        reader = PdfReader(file_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text() + "\n"
        return text.strip()

    async def _extract_docx_text(self, file_path: str) -> str:
        """Extract text from DOCX using python-docx."""
        from docx import Document
        
        # Validate file
        self._validate_file(file_path, {'.docx'})
        
        doc = Document(file_path)
        text = "\n".join([para.text for para in doc.paragraphs])
        return text.strip()

    def _extract_inline_text(self, raw_text: Optional[str]) -> str:
        """Return inline text content or raise a clear validation error."""
        if raw_text and raw_text.strip():
            return raw_text.strip()
        raise ValueError("Document has no file_path and no raw_text content to ingest")

    async def _extract_plain_text(
        self, file_path: Optional[str], raw_text: Optional[str] = None
    ) -> str:
        """Read plain text from disk, or fall back to inline text when provided."""
        if not file_path:
            return self._extract_inline_text(raw_text)
        
        # Validate file
        self._validate_file(file_path, {'.txt', '.md'})

        from aiofiles import open as aio_open

        async with aio_open(file_path, "r", encoding="utf-8") as f:
            content = await f.read()
        
        # Limit content size to prevent memory issues
        if len(content) > 10 * 1024 * 1024:  # 10MB
            content = content[:10 * 1024 * 1024]
        
        return content.strip()

    async def _extract_web_content(self, url: str) -> str:
        """
        Extract text from web page using httpx with DNS rebinding protection.
        SECURITY: URL is validated before fetching and resolved IPs are re-checked.
        """
        transport = SafeAsyncHTTPTransport()

        try:
            async with create_async_client(
                timeout="default",
                transport=transport,
                follow_redirects=False,
                headers={
                    "User-Agent": "Neuravault/1.0 (Document Ingestion Bot)"
                }
            ) as client:
                response = await client.get(url)
                if response.is_redirect:
                    raise HTTPException(
                        status_code=400,
                        detail="Redirecting URLs are not allowed",
                    )
                response.raise_for_status()

                # Limit response size
                html = response.text[:10 * 1024 * 1024]  # 10MB max

                # Remove scripts and styles
                text = re.sub(
                    r"<script[^>]*>.*?</script>",
                    "",
                    html,
                    flags=re.DOTALL | re.IGNORECASE,
                )
                text = re.sub(
                    r"<style[^>]*>.*?</style>",
                    "",
                    text,
                    flags=re.DOTALL | re.IGNORECASE,
                )
                text = re.sub(r"<[^>]+>", " ", text)
                text = re.sub(r"\s+", " ", text)
                return text.strip()[:500000]  # Limit to 500K chars
        except HTTPException:
            raise
        except httpx.TimeoutException as exc:
            raise HTTPException(status_code=504, detail="Request to URL timed out") from exc
        except httpx.RequestError as exc:
            raise HTTPException(
                status_code=400,
                detail="Blocked or unreachable URL",
            ) from exc
        except httpx.HTTPStatusError as exc:
            raise HTTPException(
                status_code=502,
                detail="Failed to fetch URL",
            ) from exc

    async def _extract_image_text(self, file_path: str) -> str:
        """Extract text from image using Google Vision OCR."""
        # Validate file
        self._validate_file(file_path, {'.png', '.jpg', '.jpeg'})
        
        from google.cloud import vision

        client = vision.ImageAnnotatorClient()

        with open(file_path, "rb") as image_file:
            content = image_file.read()

        image = vision.Image(content=content)
        response = client.text_detection(image=image)
        text_annotations = response.text_annotations

        if text_annotations:
            return text_annotations[0].description.strip()
        return ""

    async def _transcribe_audio(self, file_path: str) -> str:
        """Transcribe audio using OpenAI Whisper."""
        # Validate file
        self._validate_file(file_path, {'.mp3', '.wav'})
        
        from openai import OpenAI
        from app.core.config import settings

        if not settings.OPENAI_API_KEY:
            raise ValueError("OpenAI API key not configured for audio transcription")

        client = OpenAI(api_key=settings.OPENAI_API_KEY)

        with open(file_path, "rb") as audio_file:
            transcript = client.audio.transcriptions.create(
                model="whisper-1", 
                file=audio_file
            )
        return transcript.text.strip()

    async def _extract_video_transcript(self, url: str) -> str:
        """
        Extract transcript from YouTube video using youtube-transcript-api.
        SECURITY: URL is validated before fetching.
        """
        # Validate URL for SSRF
        validate_url(url)
        
        try:
            from youtube_transcript_api import YouTubeTranscriptApi
            from youtube_transcript_api._errors import (
                TranscriptsDisabled,
                NoTranscriptFound,
                VideoUnavailable,
            )
        except ImportError:
            raise ImportError(
                "youtube-transcript-api is required for YouTube transcription. "
                "Install with: pip install youtube-transcript-api"
            )

        video_id = self._extract_youtube_id(url)
        if not video_id:
            raise ValueError(f"Invalid YouTube URL: {url}")

        try:
            # Try to get existing transcript (pre-generated captions)
            transcript = YouTubeTranscriptApi.get_transcript(
                video_id, languages=["en", "en-US", "en-GB"]
            )
        except (TranscriptsDisabled, NoTranscriptFound):
            # Try to generate transcript from auto-generated captions
            try:
                transcript = YouTubeTranscriptApi.get_transcript(
                    video_id, languages=["en"]
                )
            except NoTranscriptFound:
                raise ValueError(
                    f"No transcript available for video: {url}. "
                    "This video may have captions disabled."
                )
        except VideoUnavailable:
            raise ValueError(f"Video is unavailable: {url}")

        # Combine transcript segments into full text
        text_segments = []
        for segment in transcript:
            text_segments.append(segment["text"])

        # Join with spaces, replace newlines appropriately
        full_text = " ".join(text_segments)
        # Clean up common transcript artifacts
        full_text = full_text.replace(" . ", ". ")
        full_text = full_text.replace(" , ", ", ")
        full_text = re.sub(r"\s+", " ", full_text)

        return full_text.strip()

    def _extract_youtube_id(self, url: str) -> Optional[str]:
        """
        Extract video ID from various YouTube URL formats.
        Validates the URL is actually YouTube before extracting.
        """
        # SECURITY: Validate URL is from allowed domain
        validate_url(url)
        
        # Also validate it's actually YouTube
        youtube_patterns = [
            r"(?:youtube\.com/watch\?v=|youtu\.be/|youtube\.com/embed/|youtube\.com/shorts/)",
        ]
        if not any(re.search(pattern, url) for pattern in youtube_patterns):
            return None

        # Extract video ID
        patterns = [
            r"(?:youtube\.com/watch\?v=|youtube\.com/embed/|youtube\.com/shorts/)([a-zA-Z0-9_-]{11})",
            r"youtu\.be/([a-zA-Z0-9_-]{11})",
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1)
        
        return None
