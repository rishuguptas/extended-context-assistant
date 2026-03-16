import shutil
import sys
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, ExecutionEntry

def verify_story_2_6():
    print("🧪 Verification Script: Story 2.6 Hybrid Execution Tracking")
    
    # 1. Setup
    storage_root = "_storage_verify_2_6"
    shutil.rmtree(storage_root, ignore_errors=True)
    engine = MemoryEngine(storage_root=storage_root, session_id="test_session")

    # 2. Create a Task
    print("\n[Step 1] Creating Task: 'Parse Q1 Data'")
    entry = ExecutionEntry(content="Parse Q1 Data", goal="Parse Q1 Data", status="pending")
    engine.manager.add_entry(PlaneType.EXECUTION, entry)

    # 3. Update Status with Result
    print("\n[Step 2] Marking Task Completed with Result: 'Revenue is $50M'")
    success, msg = engine.update_task_status("Parse Q1 Data", "completed", result_content="Revenue is $50M")
    
    print(f"Update Result: {msg}")
    if not success:
        print("❌ FAILURE: update_task_status returned False.")
        sys.exit(1)

    # 4. Verify Task Status
    tasks = engine.manager.get_entries(PlaneType.EXECUTION)
    if tasks[0].status != "completed":
        print(f"❌ FAILURE: Task status is {tasks[0].status}, expected 'completed'.")
        sys.exit(1)
    print("✅ Task status updated.")

    # 5. Verify Belief Creation
    beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    found = False
    for b in beliefs:
        if "Revenue is $50M" in b.content:
            found = True
            print(f"Found Belief: {b.content} | Status: {b.verification_status}")
            break
            
    if found:
        print("✅ SUCCESS: Execution result promoted to Belief Plane.")
    else:
        print("❌ FAILURE: Result not found in Belief Plane.")
        sys.exit(1)

if __name__ == "__main__":
    verify_story_2_6()
