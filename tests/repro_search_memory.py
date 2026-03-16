import asyncio
from memory.engine import MemoryEngine
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.schemas import PlaneType

async def repro():
    print("Initializing Agent...")
    # Mock config that points to local Ollama
    memory = MemoryEngine(session_id="repro_session")
    llm = OllamaClient(model="llama3") # Assuming standard model
    agent = ManusAgent(memory, llm)
    
    query = "help me find an accomodation in my budget in Manali for the 24-26 January, I prefer homestays over hotels, preferably quaint"
    print(f"User Query: {query}")
    
    # 1. Test Extraction Logic explicitly first
    print("\n--- Testing Extractor ---")
    intent, results = memory.extractor.extract(query)
    print(f"Intent classified as: {intent}")
    
    rules = results.get(PlaneType.RULE, [])
    print(f"Extracted Rules ({len(rules)}):")
    for r in rules:
        print(f" - {r.content}")
        
    if not rules:
        print("FAIL: No rules extracted from preferences/dates.")
        
    # 2. Test Agent Chat (Tool Use)
    # We won't run full chat if LLM is slow, but we can check the prompt and tools 
    # or dry-run the LLM if env allows. For now, let's rely on extraction failure confirmation.
    # The user already confirmed search failed. The Extraction is the easier deterministic fix.

if __name__ == "__main__":
    try:
        asyncio.run(repro())
    except Exception as e:
        print(f"Error: {e}")
