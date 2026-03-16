import os
import json
from typing import Dict, List, Optional, Any
from .schemas import PlaneType, MemoryEntry, ConversationEntry, BeliefEntry, RuleEntry, ExecutionEntry, PlaneState
import pydantic

class PlaneManager:
    def __init__(self, storage_root: str = "_storage", session_id: str = "default", thread_id: str = "main"):
        self.storage_root = storage_root
        self.session_id = session_id
        self.thread_id = thread_id
        self.thread_path = os.path.join(self.storage_root, self.session_id, self.thread_id)
        os.makedirs(self.thread_path, exist_ok=True)
        
        # In-memory cache
        self.planes: Dict[PlaneType, List[MemoryEntry]] = {
            PlaneType.CONVERSATION: [],
            PlaneType.BELIEF: [],
            PlaneType.RULE: [],
            PlaneType.EXECUTION: []
        }
        self._load_all()

    def _get_plane_file(self, plane_type: PlaneType) -> str:
        return os.path.join(self.thread_path, f"{plane_type.value}.json")


    def _load_all(self):
        for plane_type in PlaneType:
            file_path = self._get_plane_file(plane_type)
            if os.path.exists(file_path):
                with open(file_path, 'r') as f:
                    data = json.load(f)
                    state = PlaneState(**data)
                    self.planes[plane_type] = state.entries


    def _save_plane(self, plane_type: PlaneType):
        file_path = self._get_plane_file(plane_type)
        with open(file_path, 'w') as f:
            state = PlaneState(entries=self.planes[plane_type])
            f.write(state.model_dump_json(indent=2))


    def add_entry(self, plane_type: PlaneType, entry: MemoryEntry):
        # [Deduplication Logic] (Fix for Rule/Belief duplication bug)
        # Check if identical content already exists in this plane
        if plane_type in [PlaneType.RULE, PlaneType.BELIEF]:
            existing = [e for e in self.planes[plane_type] if e.content == entry.content]
            if existing:
                # Update provenance if needed, but don't add duplicate
                return

        self.planes[plane_type].append(entry)
        self._save_plane(plane_type)

    def get_entries(self, plane_type: PlaneType) -> List[MemoryEntry]:
        return self.planes[plane_type]

    def remove_entries_by_metadata(self, plane_type: PlaneType, key: str, value: Any):
        self.planes[plane_type] = [e for e in self.planes[plane_type] if e.metadata.get(key) != value]
        self._save_plane(plane_type)

    def remove_entry_by_id(self, plane_type: PlaneType, entry_id: str):
        self.planes[plane_type] = [e for e in self.planes[plane_type] if str(e.id) != entry_id]
        self._save_plane(plane_type)

    def clear_plane(self, plane_type: PlaneType):
        self.planes[plane_type] = []
        self._save_plane(plane_type)
