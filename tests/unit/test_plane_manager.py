from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import shutil
import pytest
import os
from unittest.mock import MagicMock, AsyncMock, patch

@pytest.fixture
def sample_conversation_text():
    return "help me find accommodation under $5000 in Manali. working with a CSV file. calculate total revenue."

@pytest.mark.asyncio
async def test_plane_extraction_and_isolation(sample_conversation_text):
    # Setup isolated test directory
    test_storage = "_test_storage_unit"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    with patch("memory.engine.SemanticExtractor") as mock_extractor_cls:
        mock_extractor = mock_extractor_cls.return_value
        mock_extractor.analyze = AsyncMock(return_value={
            "intent": ["RESEARCH"],
            "rules": ["Budget: $5000", "Location: Manali"],
            "beliefs": ["Working with a CSV file"],
            "tasks": ["calculate total revenue"]
        })
        
        engine = MemoryEngine(storage_root=test_storage, session_id="test_unit")
        await engine.process_turn(sample_conversation_text)
        
        snapshot = engine.get_planes_snapshot()
    
    # AC 1: Conversation Plane
    assert len(snapshot[PlaneType.CONVERSATION]) == 1
    assert snapshot[PlaneType.CONVERSATION][0].content == sample_conversation_text
    
    # AC 2: Rule Plane (Expected: Budget, Location, etc.)
    assert len(snapshot[PlaneType.RULE]) >= 2
    assert any("Budget" in r.content or "5000" in r.content for r in snapshot[PlaneType.RULE])
    
    # AC 3: Belief Plane
    assert len(snapshot[PlaneType.BELIEF]) >= 1
    
    # AC 4: Execution Plane
    assert len(snapshot[PlaneType.EXECUTION]) >= 1

    # AC 5: Zero Bleed
    rules = [e.content for e in snapshot[PlaneType.RULE]]
    assert any("$5000" in r for r in rules) # At least one budget rule
    assert all("CSV" not in r for r in rules) # No belief leakage in rules

    # Cleanup
    shutil.rmtree(test_storage)
