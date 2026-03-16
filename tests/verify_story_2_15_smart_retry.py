import pytest
import asyncio
from unittest.mock import MagicMock
from memory.schemas import ConversationEntry, IntentType
from agents.manus_agent import ManusAgent

# Mock PlaneManager and Helper classes
class MockMemoryManager:
    def get_entries(self, plane):
        return []

class MockMemoryEngine:
    def __init__(self):
        self.manager = MockMemoryManager()

@pytest.mark.asyncio
async def test_smart_retry_logic():
    print("\n=== VERIFYING STORY 2.15: SMART RETRY ===\n")
    
    # Setup Agent with Mock Memory
    memory = MockMemoryEngine()
    client = MagicMock()
    agent = ManusAgent(memory, client)
    
    # Scenario 1: Basic Retry
    # History: [User: "Find NVIDIA price", Assistant: "Error", User: "Retry"]
    history_1 = [
        ConversationEntry(role="user", content="Find NVIDIA price"),
        ConversationEntry(role="assistant", content="API Error"),
        ConversationEntry(role="user", content="Retry") # Current turn
    ]
    # We pass history EXCLUDING current turn to the resolver (simulating past)
    past_history_1 = history_1[:-1]
    
    context = await agent._resolve_retry_context(past_history_1)
    print(f"Test 1 (Basic): Expected 'Find NVIDIA price', Got '{context}'")
    assert context == "Find NVIDIA price"

    # Scenario 2: Recursive Retry (Loop escape)
    # History: [User: "Run tests", Asst: "Fail", User: "Retry", Asst: "Fail", User: "Try again"]
    history_2 = [
        ConversationEntry(role="user", content="Run tests"),
        ConversationEntry(role="assistant", content="Fail 1"),
        ConversationEntry(role="user", content="Retry"),
        ConversationEntry(role="assistant", content="Fail 2"),
        ConversationEntry(role="user", content="Try again")
    ]
    past_history_2 = history_2[:-1]
    
    context = await agent._resolve_retry_context(past_history_2)
    print(f"Test 2 (Recursion): Expected 'Run tests', Got '{context}'")
    assert context == "Run tests"

    # Scenario 3: Exclusion List (Ignoring phatic chat)
    # History: [User: "Analyze data", Asst: "Done", User: "Thanks", Asst: "WC", User: "Actually, retry"]
    history_3 = [
        ConversationEntry(role="user", content="Analyze data"),
        ConversationEntry(role="assistant", content="Here is analysis"),
        ConversationEntry(role="user", content="Thanks"),
        ConversationEntry(role="assistant", content="Welcome"),
        ConversationEntry(role="user", content="Actually, retry") 
    ]
    past_history_3 = history_3[:-1]
    
    context = await agent._resolve_retry_context(past_history_3)
    print(f"Test 3 (Exclusion): Expected 'Analyze data', Got '{context}'")
    assert context == "Analyze data"

    # Scenario 4: Depth Limit
    # History: [User: "Old Intent", ... 25 turns of junk ..., User: "Retry"]
    history_long = [ConversationEntry(role="user", content="Old Intent")]
    for i in range(25):
        history_long.append(ConversationEntry(role="user", content="ok"))
    
    context = await agent._resolve_retry_context(history_long)
    print(f"Test 4 (Limit): Expected None (too deep), Got '{context}'")
    assert context is None

    print("\nSUCCESS: All Smart Retry scenarios passed.")

if __name__ == "__main__":
    asyncio.run(test_smart_retry_logic())
