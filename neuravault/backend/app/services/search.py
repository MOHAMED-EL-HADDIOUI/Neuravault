"""
Search Service with Secure Query Parameterization

This module handles semantic search operations with proper SQL parameterization
to prevent SQL injection attacks.
"""
from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.orm import Session
from fastapi import HTTPException

from app.models.chunk import Chunk
from app.models.document import Document, DocumentStatus
from .embedding import embedding_service


# Allowed source types for filtering (whitelist approach)
ALLOWED_SOURCE_TYPES = {
    "pdf", "docx", "txt", "md", "note", 
    "url", "image", "audio", "video", "webclip"
}


class SearchService:
    """
    Semantic search service using pgvector cosine similarity.
    Supports filters, pagination, and multi-language queries.
    
    Security measures:
    - All user inputs are validated and parameterized
    - Source types use whitelist filtering
    - Date formats are validated
    - Similarity thresholds are type-checked
    """

    def __init__(self, db: Session):
        self.db = db

    async def search(
        self,
        query: str,
        vault_id: str,
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[Dict[str, Any]]:
        """
        Perform semantic search across a vault.
        
        Args:
            query: Search query string
            vault_id: UUID of the vault to search
            top_k: Number of results to return
            filters: Optional filters (source_type, date_from, date_to, tags, min_similarity)
            
        Returns:
            List of search results with document info and similarity score
            
        Raises:
            ValueError: If filter parameters are invalid
        """
        # Validate and sanitize top_k
        if not isinstance(top_k, int) or top_k < 1 or top_k > 100:
            top_k = 10  # Default to safe value
        
        # Step 1: Embed the query
        query_embedding = embedding_service.embed_query(query)
        embedding_str = "[" + ",".join(map(str, query_embedding)) + "]"

        # Step 2: Build SQL query with STRICT parameterization
        where_clauses = ["c.vault_id = :vault_id", "d.status::text = :status"]
        params: Dict[str, Any] = {
            "vault_id": vault_id,
            "status": DocumentStatus.READY.value,
            "embedding": embedding_str,
            "top_k": top_k
        }

        if filters:
            # Validate source_type is a list of allowed values
            if filters.get("source_type"):
                requested_types = filters["source_type"]
                if not isinstance(requested_types, list):
                    raise ValueError("source_type must be a list")
                
                # Whitelist validation - only allow known types
                validated_types = [t for t in requested_types if t in ALLOWED_SOURCE_TYPES]
                if not validated_types:
                    raise ValueError(f"source_type must be one of: {', '.join(ALLOWED_SOURCE_TYPES)}")
                
                if validated_types:
                    where_clauses.append("d.source_type = ANY(:source_types)")
                    params["source_types"] = validated_types

            # Validate and parse date_from
            if filters.get("date_from"):
                try:
                    date_from = filters["date_from"]
                    # Validate ISO format
                    datetime.fromisoformat(date_from.replace('Z', '+00:00'))
                    where_clauses.append("d.created_at >= :date_from")
                    params["date_from"] = date_from
                except (ValueError, TypeError):
                    raise ValueError("date_from must be a valid ISO 8601 date string")

            # Validate and parse date_to
            if filters.get("date_to"):
                try:
                    date_to = filters["date_to"]
                    # Validate ISO format
                    datetime.fromisoformat(date_to.replace('Z', '+00:00'))
                    where_clauses.append("d.created_at <= :date_to")
                    params["date_to"] = date_to
                except (ValueError, TypeError):
                    raise ValueError("date_to must be a valid ISO 8601 date string")

            # Validate and bound min_similarity
            if filters.get("min_similarity"):
                try:
                    min_sim = float(filters["min_similarity"])
                    # Bound between 0 and 1
                    min_sim = max(0.0, min(1.0, min_sim))
                    where_clauses.append("1 - (c.embedding <=> :embedding) >= :min_sim")
                    params["min_sim"] = min_sim
                except (ValueError, TypeError):
                    raise ValueError("min_similarity must be a number between 0 and 1")

        # Step 3: Execute query using pgvector cosine similarity with parameterized SQL
        # The embedding string is already validated as it's generated internally
        # nosemgrep: python.sqlalchemy.security.audit.avoid-sqlalchemy-text.avoid-sqlalchemy-text - pgvector <=> operator requires raw SQL; all values are bound parameters and clauses are built from validated input only
        sql = text(f"""
            SELECT
                c.id as chunk_id,
                c.content,
                c.chunk_index,
                d.id as document_id,
                d.title as document_title,
                d.source_type,
                d.source_url,
                1 - (c.embedding <=> :embedding::vector) AS similarity
            FROM chunks c
            JOIN documents d ON c.document_id = d.id
            WHERE {' AND '.join(where_clauses)}
            ORDER BY c.embedding <=> :embedding::vector
            LIMIT :top_k
        """)

        results = self.db.execute(sql, params).fetchall()

        # Step 4: Format results with minimum relevance threshold
        formatted_results = []
        MIN_RELEVANCE_THRESHOLD = 0.5  # Minimum similarity to return
        
        for row in results:
            if row.similarity > MIN_RELEVANCE_THRESHOLD:
                formatted_results.append({
                    "chunk_id": str(row.chunk_id),
                    "document_id": str(row.document_id),
                    "document_title": row.document_title,
                    "content": row.content,
                    "source_type": row.source_type,
                    "source_url": row.source_url,
                    "chunk_index": row.chunk_index,
                    "similarity": float(row.similarity)
                })

        return formatted_results

    def get_related_documents(
        self,
        document_id: str,
        vault_id: str,
        top_k: int = 5,
        threshold: float = 0.7
    ) -> List[Dict[str, Any]]:
        """
        Find documents semantically similar to a given document.
        Uses the mean embedding of the source document's chunks.
        """
        # Validate and bound parameters
        if not isinstance(top_k, int) or top_k < 1 or top_k > 50:
            top_k = 5
        
        threshold = max(0.0, min(1.0, float(threshold)))

        # Get source document
        source_doc = self.db.query(Document).filter(
            Document.id == document_id,
            Document.vault_id == vault_id
        ).first()

        if not source_doc:
            return []

        # Get chunks with embeddings
        chunks = self.db.query(Chunk).filter(
            Chunk.document_id == document_id
        ).all()

        if not chunks or chunks[0].embedding is None:
            return []

        # Calculate mean embedding from chunks
        import numpy as np
        embeddings = np.array([c.embedding for c in chunks if c.embedding is not None])
        mean_embedding = np.mean(embeddings, axis=0).tolist()

        embedding_str = "[" + ",".join(map(str, mean_embedding)) + "]"

        # Parameterized SQL query
        sql = text("""
            SELECT
                d.id as document_id,
                d.title,
                d.source_type,
                d.created_at,
                1 - (
                    (SELECT AVG(c2.embedding) FROM chunks c2 WHERE c2.document_id = d.id) <=> :embedding::vector
                ) AS similarity
            FROM documents d
            WHERE d.vault_id = :vault_id
              AND d.id != :doc_id
              AND d.status::text = :status
            ORDER BY similarity DESC
            LIMIT :top_k
        """)

        results = self.db.execute(sql, {
            "embedding": embedding_str,
            "vault_id": vault_id,
            "doc_id": document_id,
            "top_k": top_k,
            "status": DocumentStatus.READY.value
        }).fetchall()

        return [{
            "document_id": str(r.document_id),
            "title": r.title,
            "source_type": r.source_type,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "similarity": float(r.similarity)
        } for r in results if r.similarity >= threshold]

    def search_by_tag(
        self,
        vault_id: str,
        tag_name: str,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search documents by tag name using semantic similarity.
        
        Args:
            vault_id: UUID of the vault
            tag_name: Tag name to search for
            top_k: Maximum results
            
        Returns:
            List of matching documents with tag similarity
        """
        # Validate parameters
        if not isinstance(top_k, int) or top_k < 1 or top_k > 100:
            top_k = 10
        
        # Sanitize tag name
        tag_name = tag_name.strip()[:100]  # Limit length
        
        if not tag_name:
            return []

        # Generate embedding for tag
        tag_embedding = embedding_service.embed_tag_name(tag_name)
        embedding_str = "[" + ",".join(map(str, tag_embedding)) + "]"

        # Search using semantic similarity
        sql = text("""
            SELECT DISTINCT
                d.id as document_id,
                d.title,
                d.source_type,
                d.created_at,
                1 - (dt.embedding <=> :embedding::vector) AS similarity
            FROM document_tags dt
            JOIN documents d ON dt.document_id = d.id
            WHERE d.vault_id = :vault_id
              AND d.status::text = :status
              AND 1 - (dt.embedding <=> :embedding::vector) > 0.5
            ORDER BY similarity DESC
            LIMIT :top_k
        """)

        results = self.db.execute(sql, {
            "embedding": embedding_str,
            "vault_id": vault_id,
            "status": DocumentStatus.READY.value,
            "top_k": top_k
        }).fetchall()

        return [{
            "document_id": str(r.document_id),
            "title": r.title,
            "source_type": r.source_type,
            "created_at": r.created_at.isoformat() if r.created_at else None,
            "tag_similarity": float(r.similarity)
        } for r in results]
