import asyncio
import shutil
import os
from memory.engine import MemoryEngine
from memory.schemas import PlaneType

async def test_belief_promotion():
    print("=== TESTING BELIEF PROMOTION ===\n")
    
    # Use a specific session for testing
    session_id = "belief_test_session"
    thread_id = "main"
    
    # Cleanup previous test if exists
    if os.path.exists(f"_storage/{session_id}"):
        shutil.rmtree(f"_storage/{session_id}")
        
    engine = MemoryEngine(session_id=session_id, thread_id=thread_id)
    
    # Mock Facts
    facts = [
        {"entity": "Test Hotel", "value": "100 USD/night", "source": "http://test.com"},
        {"entity": "Manali Weather", "value": "-5C", "source": "http://weather.com"}
    ]
    
    print(f"[1] Promoting {len(facts)} facts to Belief Plane...")
    
    # Call promote_facts
    await engine.intelligence.promote_facts(facts, engine)
    
    # Verify in Memory
    entries = engine.manager.get_entries(PlaneType.BELIEF)
    print(f"[2] Retrieved {len(entries)} entries from Belief Plane.")
    
    for entry in entries:
        print(f"    - ID: {entry.id}")
        print(f"      Content: {entry.content}")
        print(f"      Provenance: {entry.provenance}")
        print(f"      Status: {entry.verification_status}")
        
    if len(entries) != 2:
        print("FAIL: Expected 2 belief entries.")
        return

    # Verify Persistence (Reload Engine)
    print("[3] Verifying Persistence (Reloading Engine)...")
    engine2 = MemoryEngine(session_id=session_id, thread_id=thread_id)
    entries2 = engine2.manager.get_entries(PlaneType.BELIEF)
    
    if len(entries2) == 2:
        print("PASS: Beliefs persisted correctly.")
    else:
        print(f"FAIL: Persistence check failed. Found {len(entries2)} entries.")

if __name__ == "__main__":
    asyncio.run(test_belief_promotion())
