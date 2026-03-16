import asyncio
import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())

from agents.llm_client import OllamaClient
from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine
from memory.schemas import PlaneType

async def test_epic_2_complete():
    print("Testing Complete Epic 2 Flow...")
    
    # 1. Setup
    engine = MemoryEngine(storage_root="_storage_verify_epic_2", session_id="final_verify")
    # Force mock results to be predictable
    from tools.rlm_tools import RLMTools
    # We can't easily mock the tool logic without modifying the engine, 
    # but the existing MockSearchProvider is fine.
    
    llm = OllamaClient(model="llama3.1:latest")
    agent = ManusAgent(engine, llm)
    
    # 2. Add a rule
    from memory.schemas import RuleEntry
    engine.manager.add_entry(PlaneType.RULE, RuleEntry(content="Always look for weather information when asked about travel or outdoors."))
    
    # 3. Chat
    print("Sending message: 'I am going to Tokyo tomorrow. Should I take an umbrella?'")
    result = await agent.chat("I am going to Tokyo tomorrow. Should I take an umbrella?")
    
    print("\n--- RESPONSE ---")
    print(result["response"])
    print("\n--- EXECUTION LOG ---")
    print(result["metadata"]["execution_log"])
    
    # 4. Check Belief Plane for discovery (Story 6.5)
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    print("\n--- BELIEF PLANE ENTRIES ---")
    for b in beliefs:
        print(f"[{b.verification_status}] {b.content} (Source: {b.provenance})")
    
    # 5. Summary
    if any("Tokyo" in b.content for b in beliefs):
        print("\n✅ Verification SUCCESS: Discovery about Tokyo was synthesized and stored in the Belief Plane.")
    else:
        print("\n❌ Verification FAILURE: No Tokyo-related discovery found in Belief Plane.")

if __name__ == "__main__":
    asyncio.run(test_epic_2_complete())
