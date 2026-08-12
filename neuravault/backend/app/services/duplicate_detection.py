"""
Duplicate Detection Service
Prevents redundant document processing and reduces AI costs
"""

import hashlib
from typing import Optional, Tuple
from sqlalchemy.orm import Session
from sqlalchemy import and_

from app.models.document import Document


class DuplicateDetectionService:
    """Service for detecting duplicate documents before processing"""

    @staticmethod
    def compute_content_hash(content: str) -> str:
        """
        Compute SHA-256 hash of document content
        Used for duplicate detection
        """
        return hashlib.sha256(content.encode('utf-8')).hexdigest()

    @staticmethod
    def check_duplicate(
        db: Session,
        vault_id: str,
        content_hash: str
    ) -> Optional[Document]:
        """
        Check if a document with the same content hash exists in the vault
        Returns the existing document if found, None otherwise
        """
        return db.query(Document).filter(
            and_(
                Document.vault_id == vault_id,
                Document.content_hash == content_hash,
                Document.status != 'failed'  # Don't match failed documents
            )
        ).first()

    @staticmethod
    def check_duplicate_by_url(
        db: Session,
        vault_id: str,
        url: str
    ) -> Optional[Document]:
        """
        Check if a document from the same URL exists in the vault
        Returns the existing document if found, None otherwise
        """
        return db.query(Document).filter(
            and_(
                Document.vault_id == vault_id,
                Document.source_url == url,
                Document.status != 'failed'
            )
        ).first()

    @staticmethod
    def find_similar_documents(
        db: Session,
        vault_id: str,
        filename: str,
        threshold: float = 0.8
    ) -> list[Document]:
        """
        Find documents with similar filenames
        Uses fuzzy matching to detect potential duplicates
        """
        # Simple approach: check for exact filename match
        # More sophisticated: use Levenshtein distance
        similar = db.query(Document).filter(
            and_(
                Document.vault_id == vault_id,
                Document.filename.ilike(f"%{filename}%"),
                Document.status != 'failed'
            )
        ).limit(5).all()

        return similar

    @staticmethod
    def mark_as_duplicate(
        db: Session,
        document: Document,
        original_document_id: str
    ):
        """
        Mark a document as a duplicate of another
        Stores reference to original document
        """
        document.meta = document.meta or {}
        document.meta['is_duplicate'] = True
        document.meta['original_document_id'] = original_document_id
        document.status = 'duplicate'
        db.commit()
