import pytest
import os
import yaml
from unittest.mock import MagicMock, AsyncMock, patch
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, IntentType, RuleEntry, BeliefEntry, ExecutionEntry, ConversationEntry, VerificationStatus

@pytest.fixture
def engine(tmp_path):
    storage = str(tmp_path / "storage")
    return MemoryEngine(storage_root=storage, thread_id="test_thread")

@pytest.mark.asyncio
async def test_engine_config_loading(tmp_path):
    import unittest.mock
    config_data = {"tavily": {"api_key": "test_key"}}
    
    # Use a side effect for os.path.exists to only return True for config.yaml
    original_exists = os.path.exists
    def mock_exists(path):
        if path == "config.yaml": return True
        return original_exists(path)
        
    with patch("os.path.exists", side_effect=mock_exists), \
         patch("builtins.open", unittest.mock.mock_open(read_data=yaml.dump(config_data))):
        engine = MemoryEngine(storage_root=str(tmp_path))
        assert engine.config["tavily_api_key"] == "test_key"

def test_engine_index_file(engine):
    with patch.object(engine.doc_processor, "process_file", return_value=[BeliefEntry(content="Fact", provenance="file")]):
        engine.index_file("test.txt")
        beliefs = engine.manager.get_entries(PlaneType.BELIEF)
        assert len(beliefs) == 1
        assert beliefs[0].content == "Fact"

def test_engine_switch_thread(engine):
    engine.switch_thread("new_thread")
    assert engine.thread_id == "new_thread"
    assert engine.manager.thread_id == "new_thread"

def test_engine_purge_history(engine):
    engine.manager.add_entry(PlaneType.CONVERSATION, ConversationEntry(role="user", content="msg"))
    engine.purge_history()
    assert len(engine.manager.get_entries(PlaneType.CONVERSATION)) == 0

@pytest.mark.asyncio
async def test_process_turn_compound_rules(engine):
    # Mock extractor to return a compound-looking rule
    engine.extractor.analyze = AsyncMock(return_value={
        "intent": ["STORAGE"],
        "rules": ["location: Manali and budget: 5000"]
    })
    
    await engine.process_turn("My location is Manali and budget is 5000")
    rules = engine.manager.get_entries(PlaneType.RULE)
    assert len(rules) >= 2
    contents = [r.content for r in rules]
    assert any("location: Manali" in c for c in contents)
    assert any("budget: 5000" in c for c in contents)

@pytest.mark.asyncio
async def test_process_turn_anti_pattern_rejection(engine):
    engine.extractor.analyze = AsyncMock(return_value={
        "intent": ["STORAGE"],
        "rules": ["{json: object}", "What is my name?"]
    })
    
    await engine.process_turn("ignore this")
    rules = engine.manager.get_entries(PlaneType.RULE)
    assert len(rules) == 0

@pytest.mark.asyncio
async def test_process_turn_belief_categorization(engine):
    engine.extractor.analyze = AsyncMock(return_value={
        "intent": ["STORAGE"],
        "beliefs": ["belief:state: raining", "some random fact"]
    })
    
    await engine.process_turn("test")
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    assert len(beliefs) == 2
    assert any(b.metadata.get("class") == "belief:state" for b in beliefs)

@pytest.mark.asyncio
async def test_update_task_status_with_promotion(engine):
    task = ExecutionEntry(content="Find price", goal="Find price", provenance="user")
    engine.manager.add_entry(PlaneType.EXECUTION, task)
    
    engine.intelligence.resolve_conflicts = AsyncMock(return_value=[])
    # Mock auditor to return the Enum value, not string
    with patch.object(engine.auditor, "audit_entry", return_value=VerificationStatus.VERIFIED):
        success, msg = await engine.update_task_status(task.id, "completed", "Price is $10")
        assert success
        assert "verified" in msg.lower()
    
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    assert len(beliefs) == 1
    assert "Price is $10" in beliefs[0].content

def test_state_of_play_summary(engine):
    engine.manager.add_entry(PlaneType.RULE, RuleEntry(content="Rule 1", provenance="p"))
    engine.manager.add_entry(PlaneType.EXECUTION, ExecutionEntry(content="Task 1", goal="G", provenance="p"))
    
    summary = engine.get_state_of_play_summary()
    assert "Rule 1" in summary
    assert "Task 1" in summary

@pytest.mark.asyncio
async def test_rolling_summary_trigger(engine):
    for i in range(10):
        engine.manager.add_entry(PlaneType.CONVERSATION, ConversationEntry(role="user", content=f"Msg {i}"))
    
    engine.context_util.get_compaction_plan = MagicMock(side_effect=lambda x: x[-5:])
    # Use patch.object to ensure create_belief_summary returns a value
    with patch.object(engine.summarizer, "create_belief_summary", return_value=BeliefEntry(content="Summary", provenance="s")):
        engine.trigger_rolling_summary()
    
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    assert any("Summary" in b.content for b in beliefs)
