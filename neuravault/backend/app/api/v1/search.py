from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID

from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.services.search import SearchService
from app.schemas.search import SearchRequest, SearchResponse, SearchResultItem

router = APIRouter(prefix="/search", tags=["search"])

@router.post("", response_model=SearchResponse)
async def semantic_search(
    request: SearchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Perform semantic search across a vault with full request validation.

    The search uses Gemini Embedding 2 for semantic similarity matching.
    Results are ranked by cosine similarity and filtered based on provided criteria.
    """
    # Validate vault access
    require_vault_access(db, UUID(request.vault_id), current_user.id)

    # Perform search
    search_service = SearchService(db)
    results = await search_service.search(
        query=request.query,
        vault_id=request.vault_id,
        top_k=request.top_k,
        filters=request.filters.model_dump() if request.filters else None
    )

    # Convert to response model
    result_items = [
        SearchResultItem(
            chunk_id=r.get("chunk_id", ""),
            document_id=r.get("document_id", ""),
            document_title=r.get("document_title", "Untitled"),
            content=r.get("content", ""),
            source_type=r.get("source_type", "unknown"),
            similarity=r.get("similarity", 0.0),
            metadata=r.get("metadata", {})
        )
        for r in results
    ]

    return SearchResponse(
        results=result_items,
        total=len(result_items),
        query=request.query,
        filters_applied=request.filters
    )
