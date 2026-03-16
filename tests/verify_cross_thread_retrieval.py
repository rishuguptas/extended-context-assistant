import asyncio
import sys
import os
import json
import logging
from datetime import datetime

# Setup path
sys.path.append(os.getcwd())

from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType, ConversationEntry

# Configure logging
logging.basicConfig(level=logging.INFO)

async def test_cross_thread_retrieval():
    print("\n--- [VERIFY] STORY 1.7: CROSS-THREAD RETRIEVAL ---")
    
    session_id = f"test_session_{int(datetime.now().timestamp())}"
    
    # 1. SETUP THREAD A - Seed a fact
    print("Seeding fact in Thread A...")
    engine_a = MemoryEngine(session_id=session_id, thread_id="thread_a")
    secret_fact = "The diamond jewellery scam involved a 0% making charge bait-and-switch."
    engine_a.manager.add_entry(PlaneType.CONVERSATION, ConversationEntry(
        content=f"User: Can you explain the {secret_fact}",
        role="user"
    ))
    engine_a.manager._save_plane(PlaneType.CONVERSATION)
    
    # 2. SETUP THREAD B - Agent query
    print("Querying in Thread B...")
    engine_b = MemoryEngine(session_id=session_id, thread_id="thread_b")
    client = OllamaClient()
    agent = ManusAgent(engine_b, client)
    
    user_query = "What did we discuss about a diamond jewellery scam earlier in another thread?"
    print(f"User Query: {user_query}")
    
    result = await agent.chat(user_query)
    
    response = result["response"]
    metadata = result["metadata"]
    
    print(f"\nAgent Response: {response}")
    print(f"Execution Log: \n{metadata['execution_log']}")
    
    # 3. VERIFY
    assert "0%" in response or "making charge" in response, "Agent failed to retrieve fact from other thread."
    assert "deep_history_search" in metadata["execution_log"], "Agent did not use deep_history_search tool."
    
    print("\n[SUCCESS] Cross-Thread Retrieval Verified.")

if __name__ == "__main__":
    asyncio.run(test_cross_thread_retrieval())
