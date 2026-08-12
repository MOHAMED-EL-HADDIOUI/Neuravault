from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from uuid import UUID
from typing import Dict, Any, List

from app.core.database import get_db
from app.models.user import User
from app.services.graph import GraphService
from app.models.knowledge_edge import KnowledgeEdge
from app.api.deps import require_vault_access
from app.api.v1.auth import get_current_user

router = APIRouter(prefix="/graph", tags=["knowledge-graph"])

@router.get("/{vault_id}")
async def get_knowledge_graph(
    vault_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get knowledge graph data for D3.js visualization.

    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)
    """
    Get knowledge graph data for D3.js visualization.
    Returns nodes (documents) and links (semantic edges).
    """
    graph_service = GraphService(db)
    graph_data = graph_service.get_graph_data(str(vault_id))

    return graph_data

@router.get("/{vault_id}/clusters")
async def get_graph_clusters(
    vault_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get topic clusters in the knowledge graph.

    Requires authentication and vault access.
    """
    require_vault_access(db, vault_id, current_user.id)
    """Get topic clusters in the knowledge graph."""
    graph_service = GraphService(db)
    clusters = graph_service.get_clusters(str(vault_id))

    return {"clusters": clusters}

@router.post("/rebuild/{vault_id}")
async def rebuild_knowledge_graph(
    vault_id: UUID,
    threshold: float = 0.75,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Rebuild the knowledge graph for a vault.

    Recomputes all semantic edges between documents.
    Requires authentication and editor-level vault access.
    """
    require_vault_access(db, vault_id, current_user.id, required_role="editor")
    """
    Rebuild the knowledge graph for a vault.
    Recomputes all semantic edges between documents.
    """
    graph_service = GraphService(db)

    # Clear existing edges
    db.query(KnowledgeEdge).filter(
        KnowledgeEdge.vault_id == vault_id
    ).delete()
    db.commit()

    # Rebuild
    edges = graph_service.build_graph(str(vault_id), threshold=threshold)

    return {
        "message": "Knowledge graph rebuilt successfully",
        "edges_created": len(edges),
        "vault_id": str(vault_id)
    }
