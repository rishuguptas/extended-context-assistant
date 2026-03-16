import pytest
from unittest.mock import MagicMock, AsyncMock
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, IntentType, RuleEntry, BeliefEntry, ConversationEntry

@pytest.fixture
def mock_extractor():
    extractor = MagicMock()
    extractor.analyze = AsyncMock(return_value={
        "intent": ["STORAGE"],
        "rules": [],
        "beliefs": [],
        "tasks": []
    })
    return extractor

@pytest.fixture
def memory_engine_lite(test_storage_dir, mock_extractor):
    """MemoryEngine with mocked extractor for fast unit tests."""
    engine = MemoryEngine(
        thread_id="unit_test",
        storage_root=str(test_storage_dir)
    )
    engine.extractor = mock_extractor
    return engine

@pytest.mark.asyncio
async def test_process_turn_intent_extraction(memory_engine_lite, mock_extractor):
    # Setup mock return
    mock_extractor.analyze.return_value = {
        "intent": ["RESEARCH", "STORAGE"],
        "rules": ["city: Manali"],
        "beliefs": [],
        "tasks": ["Search for hotels"]
    }
    
    intents = await memory_engine_lite.process_turn("Help me find hotels in Manali")
    
    # Assertions
    assert IntentType.RESEARCH in intents
    assert IntentType.STORAGE in intents
    
    # Verify Rules were stored
    rules = memory_engine_lite.manager.get_entries(PlaneType.RULE)
    assert any(r.content == "city: Manali" for r in rules)
    
    # Verify Conversation was stored
    conv = memory_engine_lite.manager.get_entries(PlaneType.CONVERSATION)
    assert any(entry.content == "Help me find hotels in Manali" for entry in conv)

@pytest.mark.asyncio
async def test_deterministic_meta_intent_fallback(memory_engine_lite, mock_extractor):
    # LLM fails to recognize "retry" as META
    mock_extractor.analyze.return_value = {"intent": ["GENERAL"], "rules": [], "beliefs": [], "tasks": []}
    
    # But ManusAgent or MemoryEngine should handle it (ManusAgent does it currently, 
    # but let's see if we should move it to engine or just test it via ManusAgent integration)
    # Actually, the code in Step 9088 shows ManusAgent handles the fallback.
    # So we should test that in an integration test later.
    pass

def test_get_contextual_prompt_prefix(memory_engine_lite):
    # Add some rules and beliefs
    memory_engine_lite.manager.add_entry(PlaneType.RULE, RuleEntry(content="budget: 5000"))
    memory_engine_lite.manager.add_entry(PlaneType.BELIEF, BeliefEntry(content="user is expert", verification_status="verified"))
    
    prefix = memory_engine_lite.get_contextual_prompt_prefix()
    
    assert "budget: 5000" in prefix
    assert "user is expert" in prefix
    assert "Active Rules/Constraints:" in prefix
    assert "Key Beliefs" in prefix

def test_clear_transient_history_context(memory_engine_lite):
    # This is a stub currently but should be covered
    memory_engine_lite.clear_transient_history_context()
    # No crash is the success condition for now
