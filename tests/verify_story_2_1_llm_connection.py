import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.getcwd())

from agents.llm_client import OllamaClient
from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine

async def test_manus():
    print("Testing Manus Agent Connection (Story 2.1)...")
    
    # 1. Setup
    engine = MemoryEngine(storage_root="_storage_verify_2_1", session_id="verify_2_1")
    llm = OllamaClient(model="llama3.1:latest")
    agent = ManusAgent(engine, llm)
    
    # 2. Add a rule to memory (Story 2.6 verification)
    from memory.schemas import RuleEntry, PlaneType
    engine.manager.add_entry(PlaneType.RULE, RuleEntry(content="User prefers succinct answers."))
    
    # 3. Chat
    print("Sending message: 'Hello, who are you?'")
    result = await agent.chat("Hello, who are you?")
    
    print("\n--- RESPONSE ---")
    print(result["response"])
    print("\n--- METADATA ---")
    print(result["metadata"])
    
    # 4. Verify context injection
    system_prompt = result["metadata"]["system_prompt_used"]
    if "User prefers succinct answers" in system_prompt:
        print("\n✅ Verification SUCCESS: Rule 'User prefers succinct answers' was injected into the system prompt.")
    else:
        print("\n❌ Verification FAILURE: Rule was NOT found in system prompt.")

if __name__ == "__main__":
    asyncio.run(test_manus())
