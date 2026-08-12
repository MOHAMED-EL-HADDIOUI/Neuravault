from typing import List, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import text
import numpy as np
from sklearn.cluster import KMeans
from app.models.chunk import Chunk
from app.models.tag import Tag, DocumentTag
from .embedding import embedding_service

class TaggingService:
    """
    Auto-tagging service using embedding clustering.
    Clusters documents by topic and assigns semantic tags.
    """

    def __init__(self, db: Session):
        self.db = db

    def get_vault_embeddings(self, vault_id: str) -> tuple:
        """
        Fetch mean embeddings for all documents in a vault.
        Returns (doc_ids, embeddings) tuple.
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
        doc_ids = [str(r.id) for r in results]
        embeddings = [r.mean_embedding for r in results if r.mean_embedding]

        return doc_ids, embeddings

    def auto_tag_vault(
        self,
        vault_id: str,
        n_clusters: int = 20,
        confidence_threshold: float = 0.75
    ) -> List[Dict[str, Any]]:
        """
        Automatically tag documents in a vault using k-means clustering.

        Args:
            vault_id: UUID of the vault
            n_clusters: Number of clusters to create
            confidence_threshold: Minimum confidence for tag assignment

        Returns:
            List of created tags with assignments
        """
        # Step 1: Get document embeddings
        doc_ids, embeddings = self.get_vault_embeddings(vault_id)

        if len(embeddings) < 2:
            return []

        cluster_count = min(n_clusters, len(embeddings))

        # Step 2: Cluster with k-means
        X = np.array(embeddings)
        kmeans = KMeans(n_clusters=cluster_count, random_state=42, n_init=10)
        labels = kmeans.fit_predict(X)
        centroids = kmeans.cluster_centers_

        # Step 3: Define predefined tag names for matching
        predefined_tags = [
            "technology", "research", "business", "finance", "health",
            "science", "education", "news", "personal", "work",
            "ideas", "notes", "projects", "meetings", "planning"
        ]

        # Step 4: Embed tag names
        tag_embeddings = embedding_service.batch_embed(
            predefined_tags,
            task_type="CLASSIFICATION"
        )

        # Step 5: Match each cluster centroid to nearest tag
        created_tags = []
        for cluster_id in range(cluster_count):
            centroid = centroids[cluster_id]

            # Find closest tag
            similarities = np.array([
                embedding_service.cosine_similarity(centroid, te)
                for te in tag_embeddings
            ])

            best_tag_idx = int(np.argmax(similarities))
            confidence = float(similarities[best_tag_idx])

            if confidence >= confidence_threshold:
                # Create or get the tag
                tag_name = predefined_tags[best_tag_idx]
                tag = self.db.query(Tag).filter(
                    Tag.vault_id == vault_id,
                    Tag.name == tag_name
                ).first()

                if not tag:
                    tag_embedding = embedding_service.embed_tag_name(tag_name)
                    tag = Tag(
                        vault_id=vault_id,
                        name=tag_name,
                        embedding=tag_embedding,
                        is_auto=True
                    )
                    self.db.add(tag)
                    self.db.flush()

                # Assign tag to documents in this cluster
                cluster_doc_ids = [
                    doc_ids[i] for i, label in enumerate(labels)
                    if label == cluster_id
                ]

                for doc_id in cluster_doc_ids:
                    doc_tag = DocumentTag(
                        document_id=doc_id,
                        tag_id=tag.id,
                        confidence=confidence
                    )
                    self.db.merge(doc_tag)

                created_tags.append({
                    "tag_id": str(tag.id),
                    "name": tag_name,
                    "confidence": confidence,
                    "document_count": len(cluster_doc_ids)
                })

        self.db.commit()
        return created_tags

    def suggest_tags(self, text: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        Suggest tags for a piece of text based on semantic similarity.
        """
        predefined_tags = [
            "technology", "research", "business", "finance", "health",
            "science", "education", "news", "personal", "work",
            "ideas", "notes", "projects", "meetings", "planning",
            "ai", "machine-learning", "programming", "design", "marketing"
        ]

        # Embed the text
        text_embedding = embedding_service.embed_query(text)

        # Embed tag names
        tag_embeddings = embedding_service.batch_embed(
            predefined_tags,
            task_type="CLASSIFICATION"
        )

        # Calculate similarities
        suggestions = []
        for i, tag_name in enumerate(predefined_tags):
            sim = embedding_service.cosine_similarity(
                text_embedding,
                tag_embeddings[i]
            )
            if sim > 0.5:
                suggestions.append({
                    "tag": tag_name,
                    "confidence": sim
                })

        # Sort by confidence and return top_k
        suggestions.sort(key=lambda x: x["confidence"], reverse=True)
        return suggestions[:top_k]
