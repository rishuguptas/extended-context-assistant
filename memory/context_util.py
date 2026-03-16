from typing import List
from .schemas import MemoryEntry

class TokenUtil:
    @staticmethod
    def estimate_tokens(text: str) -> int:
        """
        Simple heuristic: 1 token ~= 4 characters.
        In a production system, this would use tiktoken or a local tokenizer.
        """
        return len(text) // 4

class ContextUtil:
    def __init__(self, soft_limit: int = 4000, hard_limit: int = 8000):
        self.soft_limit = soft_limit
        self.hard_limit = hard_limit

    def calculate_total_tokens(self, entries: List[MemoryEntry]) -> int:
        total = 0
        for entry in entries:
            if hasattr(entry, 'content') and isinstance(entry.content, str):
                total += TokenUtil.estimate_tokens(entry.content)
        return total

    def is_above_soft_limit(self, total_tokens: int) -> bool:
        return total_tokens >= self.soft_limit

    def get_compaction_plan(self, entries: List[MemoryEntry]) -> List[MemoryEntry]:
        """
        Simple sliding window: Keep only the most recent entries that fit within the soft limit.
        """
        total = 0
        kept_entries = []
        for entry in reversed(entries):
            tokens = TokenUtil.estimate_tokens(str(entry.content))
            if total + tokens <= self.soft_limit:
                kept_entries.insert(0, entry)
                total += tokens
            else:
                break
        return kept_entries
