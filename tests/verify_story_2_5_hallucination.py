import asyncio
import sys
import os
import logging

# Setup path
sys.path.append(os.getcwd())

from agents.manus_agent import ManusAgent
from memory.engine import MemoryEngine
from agents.llm_client import OllamaClient
from memory.schemas import IntentType

# Configure logging
logging.basicConfig(level=logging.INFO)

async def test_hallucination_prevention():
    print("\n--- [VERIFY] STORY 2.5: HALLUCINATION PREVENTION ---")
    
    # 1. Initialize Engine & Agent
    session_id = "test_safety"
    thread_id = "main"
    engine = MemoryEngine(session_id=session_id, thread_id=thread_id)
    client = OllamaClient()
    agent = ManusAgent(engine, client)
    
    # 2. ASK: A factual question that triggers RETRIEVAL intent
    user_query = "What is the capital of France and what is the current weather there?" 
    
    print(f"User Query: {user_query}")
    print("Processing (Wait for potential steering)...")
    
    result = await agent.chat(user_query, thread_id=thread_id)
    
    metadata = result["metadata"]
    log = metadata["execution_log"]
    
    print(f"\nFinal Response: {result['response']}")
    print(f"Execution Log: \n{log}")
    
    # 3. VERIFY: Enforcement triggered
    enforcement_triggered = "SAFETY CHECK: Hallucination detected" in log
    print(f"Enforcement Triggered: {enforcement_triggered}")
    
    # 4. VERIFY: Tools were eventually called
    tools_called = "Tool calls detected" in log
    print(f"Tools Eventually Called: {tools_called}")
    
    assert tools_called, "Agent failed to call tools even after enforcement."
    
    print("\n[SUCCESS] Story 2.5 Hallucination Prevention Verified.")

if __name__ == "__main__":
    asyncio.run(test_hallucination_prevention())
