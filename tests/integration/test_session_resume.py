from memory.engine import MemoryEngine
from memory.schemas import PlaneType, ExecutionStatus
import os
import shutil

def test_full_session_restoration_and_summary():
    # Setup isolated test directory
    test_storage = "_test_storage_resume"
    session_id = "test_resume_session"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Phase 1: Initialize session and add various plane entries
    engine1 = MemoryEngine(storage_root=test_storage, session_id=session_id)
    engine1.process_turn("My budget is $5000 and I need to scan a CSV file to find revenue.")
    
    # Verify State of Play Summary in Phase 1
    summary1 = engine1.get_state_of_play_summary()
    assert "Pending Tasks:" in summary1
    assert "revenue" in summary1
    assert "Budget: $5000" in summary1
    
    # Phase 2: Simulate restart and verify restoration
    engine2 = MemoryEngine(storage_root=test_storage, session_id=session_id)
    
    # Check if entries are preserved with correct subclasses
    snapshot = engine2.get_planes_snapshot()
    assert len(snapshot[PlaneType.RULE]) == 1
    assert "$5000" in snapshot[PlaneType.RULE][0].content
    
    assert len(snapshot[PlaneType.EXECUTION]) == 1
    assert snapshot[PlaneType.EXECUTION][0].status == "pending"
    
    # Check State of Play Summary in Phase 2 (Restored)
    summary2 = engine2.get_state_of_play_summary()
    assert summary2 == summary1
    
    # Phase 3: Update a task to completed and verify summary change
    tasks = engine2.manager.get_entries(PlaneType.EXECUTION)
    tasks[0].status = ExecutionStatus.COMPLETED
    engine2.manager._save_plane(PlaneType.EXECUTION)
    
    summary3 = engine2.get_state_of_play_summary()
    assert "No pending tasks." in summary3

    # Cleanup
    shutil.rmtree(test_storage)
