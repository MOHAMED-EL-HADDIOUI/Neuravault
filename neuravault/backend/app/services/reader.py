from typing import List, Dict, Any
from sqlalchemy.orm import Session
from .prompts import build_rag_prompt

class RAGService:
    """
    Retrieval-Augmented Generation service for chat interface.
    Retrieves relevant chunks, re-ranks, and generates grounded answers.
    """

    def __init__(self, db: Session):
        self.db = db
        self.max_context_chunks = 10
        self.max_context_tokens = 2000

    async def retrieve_context(
        self,
        query: str,
        vault_id: str,
        top_k: int = 15
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant chunks for a query using semantic search.
        """
        from .search import SearchService

        search_service = SearchService(self.db)
        results = await search_service.search(
            query=query,
            vault_id=vault_id,
            top_k=top_k,
            filters={"min_similarity": 0.6}
        )
        return results

    def build_context_prompt(
        self,
        query: str,
        chunks: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Build a prompt with retrieved context for the LLM.
        """
        return build_rag_prompt(
            query=query,
            chunks=chunks,
            max_context_chunks=self.max_context_chunks,
            max_context_tokens=self.max_context_tokens,
        )

    def format_citation(
        self,
        chunk: Dict[str, Any],
        source_num: int
    ) -> Dict[str, Any]:
        """
        Format a chunk as a citation source.
        """
        return {
            "source_num": source_num,
            "chunk_id": chunk["chunk_id"],
            "document_id": chunk["document_id"],
            "document_title": chunk["document_title"],
            "excerpt": chunk["content"][:500] + ("..." if len(chunk["content"]) > 500 else ""),
            "similarity": chunk["similarity"]
        }
