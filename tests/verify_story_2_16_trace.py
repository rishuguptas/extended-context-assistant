
import asyncio
import os
import sys
import json
from unittest.mock import MagicMock, AsyncMock

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine
from memory.schemas import IntentType, PlaneType

async def verify_trace_and_enforcement():
    print("Starting Story 2.16 & 2.17 Verification...")
    
    # Setup mock memory
    memory = MemoryEngine()
    
    # Create Agent
    mock_llm = MagicMock()
    agent = ManusAgent(memory, mock_llm)
    
    # 1. Test Case: Faked Tool Call
    # Simulating a model that says "I will use web_search" but doesn't produce a tool call block
    print("\n--- Test Case 1: Faked Tool Call Detection ---")
    
    # Mock LLM to return a "faked" tool call in text
    agent.llm.chat = AsyncMock(side_effect=[
        {
            "message": {
                "role": "assistant",
                "content": "<thought>I need to find homestays in Manali. I will use the web_search tool now.</thought>\nOne option is Snow Valley (fake)."
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Final response after being steered.",
                "tool_calls": []
            }
        }
    ])
    
    # Mock extraction to return RESEARCH
    agent.memory.extractor.extract_intents = AsyncMock(return_value=[IntentType.RESEARCH])
    
    # Run chat
    result = await agent.chat("Find me homestays in Manali")
    
    log = result['metadata']['execution_log']
    print(f"Execution Log Snippet:\n{log}")
    
    # Assertions
    assert "SAFETY GATE" in log, "Safety gate should have triggered for faked tool call"
    assert "faked tool calls" in log.lower(), "Reason for rejection should mention faked tool calls"
    assert "Intent Analysis (Re-evaluated)" in log, "Log should contain re-evaluated intent"
    
    # 2. Test Case: Tool Execution Trace
    print("\n--- Test Case 2: Tool Execution Trace Granularity ---")
    
    # Mock LLM to return a real tool call
    agent.llm.chat = AsyncMock(side_effect=[
        {
            "message": {
                "role": "assistant",
                "content": "<thought>Searching now...</thought>",
                "tool_calls": [{"id": "call_123", "function": {"name": "web_search", "arguments": "{\"query\": \"manali\"}"}}]
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Found [1].",
                "tool_calls": []
            }
        }
    ])
    
    # Mock search tool
    memory.tools.execute_tool = AsyncMock(return_value="[RESULT] Found deep link: https://booking.com/hotel/manali-cottage-123")
    
    # Run chat
    result = await agent.chat("Search results please")
    log = result['metadata']['execution_log']
    print(f"Execution Log Snippet:\n{log}")
    
    # Assertions
    assert "Executing web_search" in log, "Should log tool execution"
    assert "Tool Result:" in log, "Should log tool result snippet"
    assert "https://booking.com/hotel/manali-cottage-123" in log, "Full URL should be in the trace"
    
    print("\nVerification Successful! 🌸")

if __name__ == "__main__":
    asyncio.run(verify_trace_and_enforcement())
