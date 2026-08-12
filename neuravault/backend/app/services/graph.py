from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np
from sklearn.cluster import DBSCAN
from app.models.document import Document, DocumentStatus
from app.models.knowledge_edge import KnowledgeEdge
from .embedding import embedding_service

class GraphService:
    """
    Knowledge graph generation service.
    Builds semantic connections between documents based on embedding similarity.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_document_embeddings(self, vault_id: str) -> Dict[str, List[float]]:
        """
        Get mean embedding for each document in a vault.
        Returns dict of {doc_id: embedding}.
        """
        sql = text("""
            SELECT d.id, AVG(c.embedding) as mean_embedding
            FROM documents d
            JOIN chunks c ON c.document_id = d.id
            WHERE d.vault_id = :vault_id
              AND c.embedding IS NOT NULL
            GROUP BY d.id
        """)

        results = self.db.execute(sql, {"vault_id": vault_id}).fetchall()
        return {
            str(r.id): r.mean_embedding.tolist() if hasattr(r.mean_embedding, 'tolist') else list(r.mean_embedding)
            for r in results if r.mean_embedding
        }

    def build_graph(
        self,
        vault_id: str,
        threshold: float = 0.75,
        max_documents: int = 500
    ) -> List[Dict[str, Any]]:
        """
        Build knowledge graph edges for a vault.
        Creates edges between documents with similarity above threshold.

        Args:
            vault_id: UUID of the vault
            threshold: Minimum similarity for creating an edge
            max_documents: Cap on documents to compare (prevents O(n^2) blowup)

        Returns:
            List of created edges
        """
        # Step 1: Get all document embeddings
        doc_embeddings = self.get_document_embeddings(vault_id)

        if not doc_embeddings:
            return []

        doc_ids = list(doc_embeddings.keys())[:max_documents]
        vectors = np.array([doc_embeddings[did] for did in doc_ids])

        # Step 2: Compute pairwise cosine similarity
        n = len(vectors)
        edges = []

        # Normalize vectors for efficient cosine similarity
        vectors_normalized = vectors / np.linalg.norm(vectors, axis=1, keepdims=True)
        similarity_matrix = vectors_normalized @ vectors_normalized.T

        # Step 3: Create edges above threshold
        for i in range(n):
            for j in range(i + 1, n):
                sim = float(similarity_matrix[i, j])
                if sim >= threshold:
                    edges.append({
                        "source_doc_id": doc_ids[i],
                        "target_doc_id": doc_ids[j],
                        "similarity": sim
                    })

        # Step 4: Store edges in database
        created_edges = []
        for edge_data in edges:
            edge = KnowledgeEdge(
                vault_id=vault_id,
                source_doc_id=edge_data["source_doc_id"],
                target_doc_id=edge_data["target_doc_id"],
                similarity=edge_data["similarity"]
            )
            self.db.merge(edge)  # Upsert
            created_edges.append({
                "id": str(edge.id),
                "source_doc_id": str(edge.source_doc_id),
                "target_doc_id": str(edge.target_doc_id),
                "similarity": edge.similarity
            })

        self.db.commit()
        return created_edges

    def get_graph_data(self, vault_id: str) -> Dict[str, Any]:
        """
        Get knowledge graph data for visualization (D3.js force-directed graph).

        Returns:
            Dict with nodes (documents) and links (edges)
        """
        # Get documents
        docs = self.db.query(Document).filter(
            Document.vault_id == vault_id,
            Document.status == DocumentStatus.READY
        ).all()

        nodes = []
        for doc in docs:
            nodes.append({
                "id": str(doc.id),
                "title": doc.title or "Untitled",
                "source_type": doc.source_type.value if hasattr(doc.source_type, "value") else str(doc.source_type),
                "created_at": doc.created_at.isoformat() if doc.created_at else None,
                "group": 1  # Can be set to cluster ID for coloring
            })

        # Get edges
        edges = self.db.query(KnowledgeEdge).filter(
            KnowledgeEdge.vault_id == vault_id
        ).all()

        links = []
        for edge in edges:
            links.append({
                "source": str(edge.source_doc_id),
                "target": str(edge.target_doc_id),
                "value": edge.similarity,  # Edge thickness
                "distance": 200 * (1 - edge.similarity)  # D3 force distance
            })

        return {
            "nodes": nodes,
            "links": links,
            "vault_id": str(vault_id)
        }

    def get_clusters(self, vault_id: str) -> List[Dict[str, Any]]:
        """
        Get topic clusters in the knowledge graph.
        Uses community detection on the similarity graph.
        """
        # Simple clustering based on document similarity groups
        doc_embeddings = self.get_document_embeddings(vault_id)

        if not doc_embeddings:
            return []

        vectors = np.array([doc_embeddings[did] for did in doc_embeddings.keys()])

        # Use DBSCAN for automatic cluster detection
        dbscan = DBSCAN(eps=0.3, min_samples=2, metric="cosine")
        labels = dbscan.fit_predict(vectors)

        # Group documents by cluster
        clusters = {}
        for i, label in enumerate(labels):
            if label == -1:
                continue  # Noise
            if label not in clusters:
                clusters[label] = []
            clusters[label].append(list(doc_embeddings.keys())[i])

        return [
            {"cluster_id": int(cid), "documents": docs}
            for cid, docs in clusters.items()
        ]
