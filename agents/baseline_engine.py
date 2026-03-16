from memory.plane_manager import PlaneManager
from memory.schemas import PlaneType, ConversationEntry
from memory.context_util import ContextUtil

class BaselineEngine:
    """
    A 'Traditional' AI Engine that only uses sliding window truncation.
    Used for performance comparison against the 4-Plane Memory Engine.
    """
    def __init__(self, storage_root: str = "_storage", session_id: str = "baseline", thread_id: str = "main", soft_limit: int = 4000):
        self.storage_root = storage_root
        self.session_id = session_id
        self.thread_id = thread_id
        self.soft_limit = soft_limit
        # Still uses PlaneManager but ONLY for conversation plane
        self.manager = PlaneManager(storage_root, session_id, thread_id)
        self.context_util = ContextUtil(soft_limit=soft_limit)

    def process_turn(self, user_text: str):
        # Only stores in conversation plane, no extraction
        entry = ConversationEntry(content=user_text, role="user")
        self.manager.add_entry(PlaneType.CONVERSATION, entry)


    def get_contextual_prompt_prefix(self) -> str:
        # NO RLM retrieval in baseline
        return "CORE CONTEXT: (No memory augmentation active)\n"

    def get_truncated_history(self) -> list:
        all_conv = self.manager.get_entries(PlaneType.CONVERSATION)
        return self.context_util.get_compaction_plan(all_conv)
