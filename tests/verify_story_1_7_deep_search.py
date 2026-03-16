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

async def test_deep_search_escape_hatch():
    print("\n--- [VERIFY] STORY 1.7: DEEP HISTORY SEARCH ---")
    
    # 1. Initialize Engine & Agent
    session_id = "test_deep_search"
    thread_id = "main"
    engine = MemoryEngine(session_id=session_id, thread_id=thread_id)
    client = OllamaClient()
    agent = ManusAgent(engine, client)
    
    # 2. SEED: Manually inject a "Deep" fact into Conversation JSON
    deep_fact = "The secret passphrase for the vault is 'ALBATROSS-99'."
    engine.manager.add_entry(PlaneType.CONVERSATION, ConversationEntry(
        content=f"User: {deep_fact}",
        role="user",
        timestamp=datetime(2023, 1, 1) # Old date
    ))
    # Ensure it's saved to disk
    engine.manager._save_plane(PlaneType.CONVERSATION)
    
    print(f"Seeded deep fact: {deep_fact}")

    # 3. ASK: A question that requires the deep fact
    user_query = "What is the secret passphrase for the vault? Search your archives if you don't remember."
    print(f"User Query: {user_query}")
    
    print("Wait for Agent to reason and call search_archive...")
    result = await agent.chat(user_query, thread_id=thread_id)
    
    response = result["response"]
    metadata = result["metadata"]
    
    print(f"\nAgent Response: {response}")
    print(f"Execution Log: \n{metadata['execution_log']}")
    
    # 4. VERIFY: Answer correctness
    assert "ALBATROSS-99" in response, "Agent failed to retrieve the fact from the archive."
    assert "deep_history_search" in metadata["execution_log"], "Agent did not use the deep_history_search tool."
    
    # 5. VERIFY: Promotion to Memory Plane (Belief or Rule)
    snapshot = engine.get_planes_snapshot()
    beliefs = snapshot.get(PlaneType.BELIEF, [])
    rules = snapshot.get(PlaneType.RULE, [])
    
    # Check both planes as semantic extraction might classify it as a fact or a constraint
    promoted = any("ALBATROSS-99" in b.content for b in beliefs) or \
               any("ALBATROSS-99" in r.content for r in rules)
    
    print(f"Fact promoted to Memory Plane: {promoted}")
    assert promoted, "Fact was not promoted to ANY memory plane after retrieval."

    print("\n[SUCCESS] Story 1.7 Deep History Search Verified.")

if __name__ == "__main__":
    asyncio.run(test_deep_search_escape_hatch())
