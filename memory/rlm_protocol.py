from typing import List, Dict, Any, Optional
from .plane_manager import PlaneManager
from .schemas import PlaneType, MemoryEntry

class RLMProtocol:
    def __init__(self, manager: PlaneManager):
        self.manager = manager

    def query_plane(self, plane_type: PlaneType, query: str) -> Dict[str, Any]:
        """
        Deterministic retrieval from a specific plane.
        Matches entries whose content contains the query string (case-insensitive).
        """
        entries = self.manager.get_entries(plane_type)
        matches = []
        for entry in entries:
            if query.lower() in str(entry.content).lower():
                matches.append(entry)
        
        return {
            "match_type": "exact" if len(matches) > 0 else "none",
            "plane": plane_type.value,
            "query": query,
            "results": [e.model_dump(mode='json') for e in matches]
        }

    def fetch_rules(self, key: str) -> Dict[str, Any]:
        """Specific helper for the Rule Plane."""
        return self.query_plane(PlaneType.RULE, key)

    def fetch_beliefs(self, key: str) -> Dict[str, Any]:
        """Specific helper for the Belief Plane."""
        return self.query_plane(PlaneType.BELIEF, key)
