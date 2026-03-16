import yaml
import os
import asyncio
from unittest.mock import MagicMock
from memory.engine import MemoryEngine, PlaneType
from tools.rlm_tools import RLMTools
from tools.search_provider import TavilySearchProvider
from agents.manus_agent import ManusAgent, ConversationEntry
from agents.llm_client import OllamaClient

async def run_verification():
    print("=== STARTING PRODUCTION VERIFICATION ===\n")
    
    # 1. Config Loading Verification
    print("[1] Verifying config.yaml loading...")
    if not os.path.exists("config.yaml"):
        print("FAIL: config.yaml not found at root.")
        return
    
    with open("config.yaml", "r") as f:
        cfg = yaml.safe_load(f)
        key_in_file = cfg.get("tavily", {}).get("api_key")
        print(f"    - Key found in file: {str(key_in_file)[:5]}...")
        
    if not key_in_file:
        print("FAIL: No tavily.api_key in config.yaml")
        return
    print("PASS: Config file valid.\n")

    # 2. Engine & Component Propagation Verification
    print("[2] Verifying Component Propagation...")
    
    # Initialize Engine
    engine = MemoryEngine(session_id="verify_test", thread_id="main")
    
    # Check Engine Config
    engine_key = engine.config.get("tavily_api_key")
    if engine_key != key_in_file:
        print(f"FAIL: Engine did not load key correctly. Got: {engine_key}")
        return
    print("    - MemoryEngine loaded key: PASS")
    
    # Check RLMTools Propagation
    tools = RLMTools(engine.rlm, engine=engine)
    
    # Check Providers in Tools
    # Access the first provider in SearchManager (Tavily)
    tavily_provider = next((p for p in tools.search_manager.providers if p.name == "Tavily"), None)
    
    if not tavily_provider:
        print("FAIL: TavilySearchProvider not found in RLMTools.")
        return
        
    # Check provider's fallback key logic works (it should use engine key on execution, or self.api_key)
    # The provider constructor was modified to take api_key OR fallback to env/default
    # But RLMTools now passes the key dynamically in execute()
    print("    - RLMTools initialized: PASS\n")

    # 3. Tool Connectivity Test (Real API Call)
    print("[3] Verifying Tool Connectivity (Tavily API)...")
    try:
        # Simulate RLMTools Logic manually to confirm the key passed works
        result = await tools.search_manager.execute("test connectivity", api_key=engine_key)
        if "Search Results" in result:
            print("PASS: Tavily API call successful.")
        else:
            print(f"FAIL: Unexpected result format: {result[:50]}...")
            return
    except Exception as e:
        print(f"FAIL: API Call threw exception: {e}")
        return
    print()

    # 4. Trace Persistence Verification
    print("[4] Verifying Trace Persistence in ManusAgent...")
    
    # Mock LLM Client
    mock_llm = MagicMock(spec=OllamaClient)
    mock_llm.model = "mock_model"
    mock_llm.chat = MagicMock()
    
    # We need to simulate an async chat call. Since MagicMock isn't async, we wrap.
    async def mock_chat(*args, **kwargs):
        return {
            "message": {
                "role": "assistant",
                "content": "This is a grounded response.",
                "tool_calls": []
            }
        }
    mock_llm.chat.side_effect = mock_chat
    
    agent = ManusAgent(engine, mock_llm)
    
    # Clear conversation plane first
    engine.manager.clear_plane(PlaneType.CONVERSATION)
    
    # Run a turn (simulated)
    # We force 'intents' to avoid the SemanticExtractor calling real LLM
    # But process_turn calls SemanticExtractor. 
    # Let's just mock process_turn on the engine
    async def mock_process_turn(*args):
        from memory.schemas import IntentType
        return [IntentType.GENERAL]
    engine.process_turn = mock_process_turn
    
    # Run Agent Chat
    response = await agent.chat("Hello test")
    
    # Verify Metadata in Response
    if "execution_log" not in response["metadata"]:
        print("FAIL: Response metadata missing execution_log")
        return
        
    # Verify Persistence in DB (JSON)
    entries = engine.manager.get_entries(PlaneType.CONVERSATION)
    # Should have User entry + Assistant entry
    assistant_entry = next((e for e in entries if e.role == "assistant"), None)
    
    if not assistant_entry:
        print("FAIL: Assistant entry not saved to DB.")
        return
        
    if "execution_log" in assistant_entry.metadata:
        print("PASS: execution_log found in persistent storage.")
    else:
        print(f"FAIL: Metadata missing execution_log. Keys found: {assistant_entry.metadata.keys()}")
        return

    print("\n=== ALL DIRECT VERIFICATION TESTS PASSED ===")

if __name__ == "__main__":
    asyncio.run(run_verification())
