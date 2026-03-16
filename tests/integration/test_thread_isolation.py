from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_thread_context_isolation():
    # Setup isolated test directory
    test_storage = "_test_storage_isolation"
    session_id = "test_session_iso"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Init engine with Thread A
    engine = MemoryEngine(storage_root=test_storage, session_id=session_id, thread_id="thread_A")
    engine.process_turn("My budget is $5000 in thread A.")
    
    # Verify Thread A has the rule
    snapshot_A = engine.get_planes_snapshot()
    assert len(snapshot_A[PlaneType.RULE]) == 1
    assert "$5000" in snapshot_A[PlaneType.RULE][0].content
    
    # Switch to Thread B
    engine.switch_thread("thread_B")
    engine.process_turn("Wait, what was my budget?") # This shouldn't find the $5000 rule in simple extractor but more importantly...
    
    # Verify Thread B is empty (No bleed from A)
    snapshot_B = engine.get_planes_snapshot()
    assert len(snapshot_B[PlaneType.RULE]) == 0
    
    # Switch back to Thread A and verify rule is still there
    engine.switch_thread("thread_A")
    snapshot_A_back = engine.get_planes_snapshot()
    assert len(snapshot_A_back[PlaneType.RULE]) == 1
    assert "$5000" in snapshot_A_back[PlaneType.RULE][0].content

    # Cleanup
    shutil.rmtree(test_storage)
