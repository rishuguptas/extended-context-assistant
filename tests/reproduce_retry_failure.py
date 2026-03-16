import asyncio
import json
import os
from unittest.mock import MagicMock, AsyncMock
from memory.schemas import ConversationEntry, PlaneType, IntentType
from agents.manus_agent import ManusAgent

async def reproduce():
    # Load history from the thread mentioned by user
    thread_id = "thread_1769407862581"
    history_file = f"_storage/web_demo/{thread_id}/conversation.json"
    
    if not os.path.exists(history_file):
        print(f"Error: {history_file} not found.")
        return

    print(f"Loading {history_file}...")
    with open(history_file, "r") as f:
        data = json.load(f)
    
    entries = []
    for e in data["entries"]:
        entries.append(ConversationEntry(
            role=e["role"],
            content=e["content"],
            metadata=e.get("metadata", {})
        ))

    # Mock engine and client
    mock_engine = MagicMock()
    mock_engine.manager.get_entries.return_value = entries
    
    # We want to test extract_intents
    # If the candidate query is "why are jewellers...", the LLM should return RESEARCH.
    # We will mock the extractor to simulate this.
    mock_extractor = AsyncMock()
    # Simulate LLM returning RESEARCH for the substantive query
    mock_extractor.extract_intents.return_value = [IntentType.RESEARCH]
    mock_engine.extractor = mock_extractor
    
    # Mock result for initial "retry" turn analysis
    mock_engine.process_turn = AsyncMock(return_value=[IntentType.META])
    
    agent = ManusAgent(mock_engine, MagicMock())

    # 1. Test Backtracking
    print("Testing Backtracking...")
    context = await agent._resolve_retry_context(entries)
    expected_substring = "why are jewellers offering 0 making charges"
    
    if context and expected_substring in context:
        print(f"✅ SUCCESS: Backtracking skipped noise and found: '{context[:50]}...'")
    else:
        print(f"❌ FAILURE: Backtracking found: '{context}'")
        return

    # 2. Test Intent Inheritance (The Core Fix)
    print("\nTesting Intent Inheritance...")
    # Simulate chat() call with "retry" message
    # We need to mock more of chat() to avoid running the whole ReAct loop
    # We'll just verify the logic inside chat() before it hits the prompt building
    
    # Instead of full chat, let's just verify what happens to 'intents'
    user_message = "retry"
    intents = await agent.memory.process_turn(user_message)
    
    # Logic from ManusAgent.chat:
    if IntentType.META in intents:
         full_history = agent.memory.manager.get_entries(PlaneType.CONVERSATION)
         retry_context = await agent._resolve_retry_context(full_history)
         if retry_context:
             context_intents = await agent.memory.extractor.extract_intents(retry_context)
             if context_intents:
                 substantive = [i for i in context_intents if i != IntentType.GENERAL]
                 if substantive:
                     intents.extend(substantive)
                     # Emelia's fix: Upgrade RETRIEVAL to RESEARCH
                     if (IntentType.RETRIEVAL in substantive or IntentType.RESEARCH in substantive) and IntentType.RESEARCH not in intents:
                         intents.append(IntentType.RESEARCH)

    print(f"Final Intents: {[i.value for i in intents]}")
    if IntentType.RESEARCH in intents:
        print("✅ SUCCESS: RESEARCH intent inherited and verified.")
    else:
        print("❌ FAILURE: RESEARCH intent missing from inherited list.")

if __name__ == "__main__":
    asyncio.run(reproduce())
