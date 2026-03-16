import asyncio
import sys
import os
import json

# Add project root to path
sys.path.append(os.getcwd())

from agents.llm_client import OllamaClient
from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine
from memory.schemas import RuleEntry, PlaneType

async def test_react_loop():
    print("Testing Manus ReAct Loop (Story 2.3 Tool Calling)...")
    
    # 1. Setup
    engine = MemoryEngine(storage_root="_storage_verify_2_3", session_id="verify_2_3")
    llm = OllamaClient(model="llama3.1:latest")
    agent = ManusAgent(engine, llm)
    
    # 2. Add a rule to memory
    engine.manager.add_entry(PlaneType.RULE, RuleEntry(content="Project budget is fixed at $2,500."))
    
    # 3. Ask a question that requires rule retrieval
    print("Sending message: 'Search the web for the current stock price of NVIDIA.'")
    result = await agent.chat("Search the web for the current stock price of NVIDIA.")
    
    print("\n--- RESPONSE ---")
    print(result["response"])
    print("\n--- EXECUTION LOG ---")
    print(result["metadata"]["execution_log"])
    
    # 4. Verify tool calling
    log = result["metadata"]["execution_log"]
    if "web_search" in log:
        print("\n✅ Verification SUCCESS: Tool 'web_search' was invoked.")
    else:
        print("\n❌ Verification FAILURE: No tool call detected in log.")

if __name__ == "__main__":
    asyncio.run(test_react_loop())
