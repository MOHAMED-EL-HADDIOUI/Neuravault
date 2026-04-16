from fastapi import APIRouter, Depends, Body, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import List, Optional, Dict, Any

from ...api.deps import require_vault_access
from ...api.v1.auth import get_current_user
from ...core.database import get_db
from ...models.user import User
from ...services.search import SearchService

router = APIRouter(prefix="/search", tags=["search"])

@router.post("")
async def semantic_search(
    request: Dict[str, Any] = Body(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Perform semantic search across a vault.

    Request body:
    {
        "query": "machine learning transformers",
        "vault_id": "uuid",
        "top_k": 10,
        "filters": {
            "source_type": ["pdf", "note"],
            "date_from": "2024-01-01",
            "tags": ["research"]
        }
    }

    Response:
    {
        "results": [
            {
                "chunk_id": "uuid",
                "document_id": "uuid",
                "document_title": "Attention Is All You Need",
                "content": "...matched passage...",
                "score": 0.923,
                "metadata": {"page": 4}
            }
        ],
        "total": 47
    }
    """
    query = request.get("query")
    vault_id = request.get("vault_id")
    top_k = request.get("top_k", 10)
    filters = request.get("filters")

    if not query or not vault_id:
        raise HTTPException(status_code=400, detail="query and vault_id are required")

    require_vault_access(db, UUID(str(vault_id)), current_user.id)

    search_service = SearchService(db)
    results = await search_service.search(
        query=query,
        vault_id=vault_id,
        top_k=top_k,
        filters=filters
    )

    return {
        "results": results,
        "total": len(results),
        "query": query
    }
