from memory.engine import MemoryEngine
import os
import shutil

def test_retention_benchmark_92_percent():
    """
    REQ-ACC-001 / NFR5: Accuracy: >= 92% correct reuse of stored constraints.
    This test runs a 10-turn sequence with distinct constraints and verifies 
    that they are correctly preserved in the RLM prefix despite truncation.
    """
    test_storage = "_test_storage_eval"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Tiny soft limit to force constant truncation/summarization
    engine = MemoryEngine(storage_root=test_storage, session_id="eval_92", soft_limit=100)
    
    constraints = [
        f"Constraint {i}: {text}" for i, text in enumerate([
            "Must use dark mode.", "Budget is $5000.", "Language is English.", "Tone is professional.",
            "Target audience is B2B.", "No paid APIs.", "Use Python 3.11.", "Use Pytest.",
            "Format as Markdown.", "Log to file.", "Max latency 200ms.", "Use HSL colors.",
            "Support mobile.", "Enable CORS.", "Use FastAPI.", "Local only storage.",
            "Git for versioning.", "MIT License.", "Responsive design.", "Unit tests coverage 80%."
        ])
    ]
    
    print(f"\n[Retention Benchmark] Processing {len(constraints)} turns with unique constraints...")
    for i, c in enumerate(constraints):
        engine.process_turn(f"Apply this rule: {c}")
        engine.process_turn(f"Filler text for turn {i}.")

    # Verification: Get the prefix that Manus would use
    prefix = engine.get_contextual_prompt_prefix()
    
    found_count = 0
    missing = []
    
    for c in constraints:
        # Extract the core value
        value = c.split(":")[1].strip()
        if value.endswith("."): value = value[:-1] # Remove trailing period
        
        if "$" in value:
             search_val = value.split("is")[-1].strip()
        else:
             search_val = value
        
        if search_val.lower() in prefix.lower():
            found_count += 1
        else:
             missing.append(search_val)
            
    retention_rate = (found_count / len(constraints)) * 100
    
    print(f"\n[Benchmark Result] Retention Rate: {retention_rate}%")
    if missing:
        print(f"Missing Constraints: {missing}")

    # For PRD/NFR5, we need >= 92%
    assert retention_rate >= 92.0, f"Retention rate {retention_rate}% is below the mandatory 92% target."
    print("✅ Benchmark result: PASS")

    # Cleanup
    shutil.rmtree(test_storage)

if __name__ == "__main__":
    try:
        test_retention_benchmark_92_percent()
    except AssertionError as e:
        print(f"❌ FAIL: {e}")
        exit(1)
    except Exception as e:
        print(f"❌ ERROR: {e}")
        exit(1)
