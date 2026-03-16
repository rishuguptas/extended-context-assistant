import os
import json
import logging
from typing import List, Dict, Any
from .schemas import PlaneType, PlaneState

logger = logging.getLogger(__name__)

class ArchiveSearcher:
    """
    Implements Deep History Search (Story 1.7).
    Scans the Conversation Plane history on disk for snippets matching a query.
    """
    def __init__(self, storage_root: str = "_storage", session_id: str = "default", thread_id: str = "main"):
        self.storage_root = storage_root
        self.session_id = session_id
        self.thread_id = thread_id
        self.thread_path = os.path.join(self.storage_root, self.session_id, self.thread_id)

    def _get_words(self, text: str) -> set:
        """Helper to extract clean words from text."""
        # Replace underscores and common delimiters with spaces for better matching
        clean_text = text.lower().replace("_", " ").replace("-", " ").replace("/", " ")
        # Basic punctuation removal for word set
        import re
        clean_text = re.sub(r'[^\w\s]', ' ', clean_text)
        return set(clean_text.split())

    def search(self, query: str) -> List[Dict[str, Any]]:
        """
        Performs a word-based hybrid search over the conversation history.
        """
        if not isinstance(query, str):
            logger.error(f"Archive Search Error: Query must be a string, got {type(query)}")
            return []
        
        results = []
        conv_file = os.path.join(self.thread_path, f"{PlaneType.CONVERSATION.value}.json")
        
        if not os.path.exists(conv_file):
            logger.info(f"Archive Search: No conversation file at {conv_file}")
            return []

        try:
            query_words = self._get_words(query)
            with open(conv_file, "r") as f:
                data = json.load(f)
                state = PlaneState(**data)
                
                # Story 1.7: Hybrid scan on Conversation Plane
                for i, entry in enumerate(state.entries):
                    content = str(entry.content).lower()
                    content_words = self._get_words(content)
                    
                    # Match if ANY meaningful word overlaps (Hybrid heuristic)
                    overlap = query_words.intersection(content_words)
                    # Filter out common short words for better precision
                    meaningful_overlap = {w for w in overlap if len(w) > 2}
                    
                    if (meaningful_overlap and len(meaningful_overlap) >= 1) or query.lower() in content:
                        # Return the entry and its index for context expansion
                        results.append({
                            "index": i,
                            "role": entry.role,
                            "content": entry.content,
                            "timestamp": entry.timestamp.isoformat() if hasattr(entry.timestamp, 'isoformat') else str(entry.timestamp)
                        })
                        
            # Return top results
            return results[:10]
        except Exception as e:
            logger.error(f"Archive Search Error: {e}")
            return []
