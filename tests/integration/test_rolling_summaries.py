from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_rolling_summaries_on_truncation():
    # Setup isolated test directory
    test_storage = "_test_storage_rolling"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Init engine with a tiny soft limit
    engine = MemoryEngine(storage_root=test_storage, session_id="test_rolling", soft_limit=10)
    
    # Turn 1: Discuss budget
    engine.process_turn("My budget is $5000.")
    
    # Turn 2: Discuss CSV
    engine.process_turn("I am scanning a CSV file.")
    
    # Turn 3: Discuss revenue (This should trigger truncation of Turn 1)
    engine.process_turn("I need to find the total revenue now.")
    
    # Verify: Summary should be in Belief Plane
    snapshot = engine.get_planes_snapshot()
    summaries = [b for b in snapshot[PlaneType.BELIEF] if "SUMMARY" in b.content]
    
    assert len(summaries) >= 1
    assert "budget" in summaries[0].content.lower()
    
    # Verify: Prompt prefix contains the summary
    prefix = engine.get_contextual_prompt_prefix()
    assert "SUMMARY" in prefix
    assert "budget" in prefix.lower()

    # Cleanup
    shutil.rmtree(test_storage)
