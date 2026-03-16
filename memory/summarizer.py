from typing import List
from .schemas import ConversationEntry, BeliefEntry, MemoryEntry

class Summarizer:
    def __init__(self, mock: bool = True):
        self.mock = mock

    def summarize(self, entries: List[ConversationEntry]) -> str:
        """
        Summarizes a list of conversation entries.
        In a real system, this sends a prompt like: 
        "Summarize the following conversation in 2 sentences: [History]"
        """
        if not entries:
            return ""
            
        if self.mock:
            # Mock summary generation
            topics = set()
            for e in entries:
                content = str(e.content).lower()
                if "budget" in content: topics.add("budget")
                if "csv" in content: topics.add("CSV data")
                if "revenue" in content: topics.add("revenue analysis")
            
            summary_text = "Previously, we discussed: " + ", ".join(topics) if topics else "General conversation."
            return f"SUMMARY: {summary_text}"
        
        # Real LLM call would go here (e.g., requests.post to localhost:11434/api/generate)
        return "LLM Summary Placeholder"

    def create_belief_summary(self, entries: List[ConversationEntry]) -> BeliefEntry:
        summary_text = self.summarize(entries)
        return BeliefEntry(
            content=summary_text,
            metadata={"type": "HistorySummary", "turn_count": len(entries)}
        )
