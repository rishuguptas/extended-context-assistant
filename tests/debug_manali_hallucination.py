import asyncio
import logging
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient

async def debug_hallucination():
    logging.basicConfig(level=logging.INFO)
    
    # Initialize components
    engine = MemoryEngine(storage_root="_storage_debug", session_id="debug_manali")
    llm_client = OllamaClient(model="llama3.2:latest") # Use the same model as the user
    agent = ManusAgent(engine, llm_client)
    
    query = "help me find an accomodation under 5000 per day for a family of 4 with kids aged 5 & 10, in Manali for the 24-26 January, I prefer homestays over hotels, preferably quaint"
    
    print(f"\n--- DEBUGGING QUERY: {query} ---\n")
    
    result = await agent.chat(query)
    
    print("\n--- AGENT RESPONSE ---\n")
    print(result["response"])
    
    print("\n--- EXECUTION LOG ---\n")
    print(result["metadata"]["execution_log"])
    
    print("\n--- INTENTS DETECTED ---\n")
    print(result["metadata"]["intents"])

if __name__ == "__main__":
    asyncio.run(debug_hallucination())
