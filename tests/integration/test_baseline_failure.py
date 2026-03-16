from agents.baseline_engine import BaselineEngine
import os
import shutil

def test_baseline_failure_to_recall_after_truncation():
    # Setup isolated test directory
    test_storage = "_test_storage_baseline"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Init baseline engine with tiny soft limit
    engine = BaselineEngine(storage_root=test_storage, session_id="test_baseline", soft_limit=9)
    
    # Turn 1: Discuss budget
    engine.process_turn("My budget is $5000.")
    
    # Turn 2: Discuss CSV (Force Truncation of Turn 1)
    # len("My budget is $5000.") = 20. 20/4 = 5 tokens.
    # len("I am scanning a CSV file.") = 25. 25/4 = 6 tokens.
    # Total 11 > 10.
    engine.process_turn("I am scanning a CSV file.")
    
    # Verify: Prompt prefix DOES NOT contain budget-info (Baseline has no RLM)
    prefix = engine.get_contextual_prompt_prefix()
    assert "budget" not in prefix.lower()
    
    # Verify: Truncated history DOES NOT contain Turn 1
    history = engine.get_truncated_history()
    history_text = " ".join([str(h.content) for h in history])
    assert "budget" not in history_text.lower()
    
    # CONCLUSION: Baseline has "Total Recall Failure" as expected.

    # Cleanup
    shutil.rmtree(test_storage)
