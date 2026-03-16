from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_infinite_context_preserves_rules():
    # Setup isolated test directory
    test_storage = "_test_storage_infinite"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Init engine with a small soft limit (e.g., 30 tokens ~= 120 chars)
    engine = MemoryEngine(storage_root=test_storage, session_id="test_infinite", soft_limit=30)
    
    # Turn 1: Establish a rule and heavy conversation
    turn1 = "My budget is $5000 and I want to talk about rockets."
    engine.process_turn(turn1)
    
    # Turn 2: Another long turn to force truncation of Turn 1
    turn2 = "Actually, let's talk about specifically Falcon 9 and its stage separation mechanics in detail."
    engine.process_turn(turn2)
    
    # Verify Truncation: Turn 1 should be gone from truncated history because Turn 2 is long
    history = engine.get_truncated_history()
    # history length 1 means Turn 1 was truncated
    assert len(history) == 1
    assert turn1 not in str(history[0].content)
    
    # Verify Preservation: The rule from Turn 1 should STILL be in the prompt prefix
    prefix = engine.get_contextual_prompt_prefix()
    assert "Budget: $5000" in prefix
    assert "CORE CONTEXT" in prefix

    # Cleanup
    shutil.rmtree(test_storage)
