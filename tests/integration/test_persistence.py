from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_persistence_after_restart(sample_conversation_text):
    # Setup isolated test directory
    test_storage = "_test_storage_int"
    session_id = "test_persistence"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Phase 1: Create and store data
    engine1 = MemoryEngine(storage_root=test_storage, session_id=session_id)
    engine1.process_turn(sample_conversation_text)
    
    # Verify data is written to disk
    assert os.path.exists(os.path.join(test_storage, session_id, "main", "conversation.json"))
    
    # Phase 2: Create new engine with same session (simulated restart)
    engine2 = MemoryEngine(storage_root=test_storage, session_id=session_id)
    snapshot = engine2.get_planes_snapshot()
    
    # Verify data is loaded back
    assert len(snapshot[PlaneType.CONVERSATION]) == 1
    assert snapshot[PlaneType.CONVERSATION][0].content == sample_conversation_text
    assert len(snapshot[PlaneType.RULE]) == 1
    assert "$5000" in snapshot[PlaneType.RULE][0].content

    # Cleanup
    shutil.rmtree(test_storage)
