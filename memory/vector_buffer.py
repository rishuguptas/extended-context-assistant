import numpy as np
import logging
from typing import List, Dict, Any, Tuple
from agents.llm_client import OllamaClient

logger = logging.getLogger(__name__)

class LightweightVectorBuffer:
    """
    In-memory vector store for session-specific RAG filtering.
    Designed for small-scale local research (0-500 chunks).
    """

    def __init__(self, client: OllamaClient = None, model: str = "nomic-bert-embed-v1.5"):
        self.client = client or OllamaClient()
        self.model = model
        self.chunks: List[str] = []
        self.metadata: List[Dict[str, Any]] = []
        self.embeddings: List[np.ndarray] = []

    async def add_documents(self, chunks: List[str], metadata: List[Dict[str, Any]] = None):
        """
        Embeds and stores document chunks.
        """
        if not chunks:
            return

        if metadata is None:
            metadata = [{} for _ in chunks]

        for chunk, meta in zip(chunks, metadata):
            embedding = await self.client.embeddings(chunk)
            if embedding:
                self.chunks.append(chunk)
                self.metadata.append(meta)
                self.embeddings.append(np.array(embedding))
        
        logger.info(f"Added {len(chunks)} chunks to VectorBuffer. Total: {len(self.chunks)}")

    def similarity_search(self, query_embedding: List[float], k: int = 5) -> List[Dict[str, Any]]:
        """
        Performs cosine similarity search using numpy.
        """
        if not self.embeddings:
            return []

        query_vec = np.array(query_embedding)
        
        # Calculate cosine similarity
        similarities = []
        for vec in self.embeddings:
            sim = np.dot(query_vec, vec) / (np.linalg.norm(query_vec) * np.linalg.norm(vec))
            similarities.append(sim)

        # Get top k indices
        top_indices = np.argsort(similarities)[::-1][:k]
        
        results = []
        for idx in top_indices:
            results.append({
                "content": self.chunks[idx],
                "metadata": self.metadata[idx],
                "score": float(similarities[idx])
            })
            
        return results

    async def query(self, text: str, k: int = 5) -> List[Dict[str, Any]]:
        """
        Full query flow: embed text -> similarity search.
        """
        query_embedding = await self.client.embeddings(text)
        if not query_embedding:
            return []
            
        return self.similarity_search(query_embedding, k=k)

    def clear(self):
        self.chunks = []
        self.metadata = []
        self.embeddings = []
