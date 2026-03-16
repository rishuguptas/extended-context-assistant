import asyncio
import json
import logging
from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType, IntentType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def verify_stories():
    engine = MemoryEngine(session_id="verification_session", thread_id="verification_thread")
    client = OllamaClient()
    agent = ManusAgent(engine, client)
    
    print("\n=== VERIFYING STORY 1.9: DEDUPLICATION ===\n")
    # Test 1: Deduplication of budget
    print("Turn 1: Budget is $5000")
    await agent.chat("Budget is $5000")
    
    print("Turn 2: Change budget to $3000")
    await agent.chat("Change budget to $3000")
    
    rules = engine.manager.get_entries(PlaneType.RULE)
    budgets = [r for r in rules if r.metadata.get("class") == "budget"]
    print(f"Budget count: {len(budgets)}")
    for b in budgets:
        print(f"  - {b.content}")
    
    if len(budgets) == 1 and "3000" in budgets[0].content:
        print("SUCCESS: Budget deduplicated correctly.")
    else:
        print("FAILURE: Budget deduplication failed.")

    print("\n=== VERIFYING STORY 2.11: RESEARCH INTENT ===\n")
    # Test 2: Identify research intent for external info
    print("Turn 3: What is the current stock price of NVIDIA?")
    result = await agent.chat("What is the current stock price of NVIDIA?")
    intents = result.get("metadata", {}).get("intents", [])
    print(f"Identified Intrnts: {intents}")
    
    if "research" in intents:
        print("SUCCESS: Research intent identified.")
    else:
        print("FAILURE: Research intent not identified.")

    print("\n=== VERIFYING STORY 6.6: STRICT ENFORCEMENT ===\n")
    # Check the execution log for Turn-0 steering if the model tried to hallucinate
    log = result.get("metadata", {}).get("execution_log", "")
    if "RESEARCH enforcement triggered" in log:
        print("SUCCESS: Safety gating (Turn-0 steering) was triggered.")
    elif "web_search" in log:
        print("SUCCESS: Model correctly used tools for research.")
    else:
        print("FAILURE: Model responded without tools for research and no steering was logged.")

if __name__ == "__main__":
    asyncio.run(verify_stories())
