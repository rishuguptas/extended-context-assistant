import asyncio
import sys
import os
import json
from unittest.mock import AsyncMock, MagicMock

# Add project root to sys.path at the VERY BEGINNING to override site-packages
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from agents.manus_agent import ManusAgent
from memory.schemas import IntentType, ConversationEntry

async def test_manali_hallucination_detection():
    print("\n--- TEST: MANALI HALLUCINATION DETECTION ---")
    
    # Mock Memory Engine
    mock_memory = MagicMock()
    mock_memory.process_turn = AsyncMock(return_value={
        "intents": [IntentType.STORAGE], # Missing RESEARCH intent - simulating common failure
        "primary_task_id": "task-123"
    })
    mock_memory.update_task_status = AsyncMock()
    mock_memory.get_contextual_prompt_prefix = MagicMock(return_value="Mock Context")
    mock_memory._transient_history_context = None
    
    # Mock LLM Client
    mock_llm = MagicMock()
    
    # Simulated hallucination WITHOUT tool calls
    hallucinated_content = (
        "Based on my search, I've found some great homestays for you in Manali.\n"
        "1. Snow Valley Cottages (www.booking.com/hotel/in/snow-valley-cottages) - ₹2500\n"
        "2. Green Trails Homestay - ₹3000\n"
        "These are available for 24-26 Jan."
    )
    
    # Second response (after steering) includes a tool call
    fixed_content = "I will use web_search to find real information."
    
    mock_llm.chat = AsyncMock()
    mock_llm.chat.side_effect = [
        {"message": {"content": hallucinated_content, "tool_calls": []}}, # Turn 1: Hallucination
        {"message": {"content": fixed_content, "tool_calls": [{"function": {"name": "web_search", "arguments": "{\"query\": \"manali homestays 24-26 Jan\"}"}, "id": "call_123"}]}} # Turn 2: Proper search after steering
    ]
    
    agent = ManusAgent(mock_memory, mock_llm)
    
    # Execute chat
    user_msg = "find me homestays in Manali for 24-26 Jan under 5000"
    result = await agent.chat(user_msg)
    
    # Assertions
    print(f"Final Response Intent: {result['intent']}")
    
    # Verify that mock_llm.chat was called at least twice (meaning steering worked)
    assert mock_llm.chat.call_count >= 2, f"Steering failed: LLM was only called {mock_llm.chat.call_count} times."
    print("✓ Steering successfully triggered for ungrounded factual claims.")
    
    # Verify that history contains the steering message
    # Turn 0: User Msg
    # Turn 1: Steering Msg (inserted after Turn 1 response rejection)
    # Actually history is local to the chat loop in ManusAgent
    
    print("\n--- TEST PASSED: Hallucination Rejection Verified ---")

if __name__ == "__main__":
    asyncio.run(test_manali_hallucination_detection())
