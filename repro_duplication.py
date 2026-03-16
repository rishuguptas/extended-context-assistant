from memory.engine import MemoryEngine
from memory.schemas import PlaneType

def test_duplication():
    import uuid
    # Use a temp storage for test with unique session
    engine = MemoryEngine(storage_root="_storage_test", session_id=f"repro_{uuid.uuid4()}")
    
    # process a turn that sets a rule
    engine.process_turn("My rule is: always use 3-column layout.")
    
    # process the same rule again
    engine.process_turn("My rule is: always use 3-column layout.")
    
    rules = engine.manager.get_entries(PlaneType.RULE)
    print(f"Rule count: {len(rules)}")
    for r in rules:
        print(f"- {r.content}")
        
    if len(rules) > 1:
        print("FAIL: Duplicates found.")
    else:
        print("PASS: No duplicates.")

if __name__ == "__main__":
    test_duplication()
