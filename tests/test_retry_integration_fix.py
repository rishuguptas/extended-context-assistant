import pytest
import asyncio
from unittest.mock import MagicMock, AsyncMock
from agents.manus_agent import ManusAgent
from memory.semantic_extractor import SemanticExtractor
from memory.schemas import ConversationEntry, IntentType, PlaneType

# Mock MemoryEngine to provide real Extractor
class MockMemoryEngine:
    def __init__(self, extractor):
        self.extractor = extractor
        self.manager = MagicMock()
        self.tools = MagicMock()
        self.auditor = MagicMock()
        
    async def process_turn(self, msg):
        return [IntentType.STORAGE] # Initial generic intent
        
    def get_contextual_prompt_prefix(self):
        return "System Prompt Prefix"

    def clear_transient_history_context(self):
        pass

@pytest.mark.asyncio
async def test_retry_crash_reproduction():
    print("\n=== REPRODUCING CRASH (RED PHASE) ===\n")
    
    # Setup Real Extractor (mocking client only)
    mock_client = MagicMock()
    mock_client.chat = AsyncMock(return_value={"message": {"content": "{}"}}) # Dummy LLM response
    extractor = SemanticExtractor(client=mock_client)
    
    # Verify method is missing (sanity check)
    if hasattr(extractor, "extract_intents"):
        print("WARNING: extract_intents ALREADY EXISTS! Test might not fail as expected.")
    else:
        print("CONFIRMED: extract_intents does not exist on SemanticExtractor.")

    # Setup Agent
    memory = MockMemoryEngine(extractor)
    agent = ManusAgent(memory, mock_client)
    
    # Mock Memory Manager to return history
    # We need enough history to trigger backtracking check
    history = [
        ConversationEntry(role="user", content="Find API docs"),
        ConversationEntry(role="assistant", content="Here they are"),
        ConversationEntry(role="user", content="Retry")
    ]
    memory.manager.get_entries.return_value = history
    
    # Mock _resolve_retry_context to return a string (simulating success)
    # This forces the code to enter the "Inherit Intents" block where the crash is.
    agent._resolve_retry_context = AsyncMock(return_value="Find API docs")
    
    # Add _resolve_retry_context to instance (it's normally there)
    
    print("Executing agent.chat('Retry')...")
    
    try:
        # Trigger the chat loop with "Retry"
        # This should hit the block: context_intents = await self.memory.extractor.extract_intents(retry_context)
        await agent.chat("Retry")
        print("SUCCESS (GREEN): Agent executed chat('Retry') without crashing.")
    except Exception as e:
        print(f"FAILURE: Caught unexpected exception: {type(e).__name__}: {e}")
        assert False, f"Agent crashed with {e}"
