from typing import List, Optional
from .schemas import MemoryEntry, VerificationStatus, PlaneType, ConversationEntry
from .plane_manager import PlaneManager

class CoveAuditor:
    def __init__(self, manager: PlaneManager):
        self.manager = manager

    def audit_entry(self, entry: MemoryEntry) -> VerificationStatus:
        """
        Simulates the Chain-of-Verification (CoVe) process.
        In a real scenario, this would involve LLM reasoning steps.
        For this POC, we use a source-grounding check in the Conversation Plane.
        """
        if not entry.content:
            return VerificationStatus.FAILED

        # 1. Self-Generated Verification Question (Logical Mapping)
        # e.g. "Does the conversation history explicitly support [content]?"
        content_str = str(entry.content).lower()
        
        # 2. Grounding Check against Conversation Plane OR Execution Plane (Story 6.2)
        history = self.manager.get_entries(PlaneType.CONVERSATION)
        execution_log = self.manager.get_entries(PlaneType.EXECUTION)
        
        # Simplified Check: Look for lexical evidence in the history or execution log
        has_evidence = False
        
        # Check Conversation
        for turn in history:
            if isinstance(turn, ConversationEntry):
                if self._verify_content_in_text(content_str, turn.content.lower()):
                    has_evidence = True
                    break
                    
        # Check Execution (Task Results)
        if not has_evidence:
            for task in execution_log:
                # Task content now includes [RESULT]: ... so we check the whole content
                if self._verify_content_in_text(content_str, task.content.lower()):
                    has_evidence = True
                    break
        
        # 3. Contradictory Fact Check (Ledger Integrity)
        # Check if we already have a VERIFIED rule/belief that contradicts this
        if has_evidence:
            if self._has_contradiction(entry):
                return VerificationStatus.FAILED
            return VerificationStatus.VERIFIED
        
        return VerificationStatus.FAILED

    def _verify_content_in_text(self, content: str, source_text: str) -> bool:
        """Simple heuristic for grounding."""
        # Handle "Budget: 5000" style content
        if "budget:" in content:
            amount = content.split("budget:")[1].strip()
            return "budget" in source_text and amount in source_text
        
        # Word-based match (lenient)
        # Check if all significant words (len > 3) are present in source
        content_words = [w for w in content.replace(":", "").lower().split() if len(w) > 3]
        if not content_words:
            return content in source_text
            
        return all(word in source_text for word in content_words)

    def _has_contradiction(self, entry: MemoryEntry) -> bool:
        """Check for existing verified facts that negate this one."""
        if entry.verification_status == VerificationStatus.FAILED:
            return True
            
        plane_type = PlaneType.RULE if "budget" in str(entry.content).lower() else PlaneType.BELIEF
        existing = self.manager.get_entries(plane_type)
        
        for item in existing:
            if item.verification_status == VerificationStatus.VERIFIED:
                # If we already have a budget and this is a different budget, it's a contradiction
                if "budget" in str(entry.content).lower() and "budget" in str(item.content).lower():
                    if entry.content != item.content:
                        return True
        return False
