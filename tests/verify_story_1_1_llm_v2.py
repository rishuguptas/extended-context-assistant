import sys
import os
import time
import logging

# Setup path
sys.path.append(os.getcwd())

from memory.engine import MemoryEngine
from memory.schemas import IntentType, PlaneType

# Configure logging
logging.basicConfig(level=logging.INFO)

def test_unified_semantic_upgrade():
    print("\n--- [VERIFY] STORY 1.1 & 1.6: UNIFIED SEMANTIC UPGRADE ---")
    engine = MemoryEngine(session_id="verify_semantic", thread_id="test_1")
    
    test_cases = [
        {
            "input": "My budget is $5000 and I prefer dark mode. Also, I am currently scanning a CSV.",
            "expected_intent": IntentType.STORAGE,
            "min_rules": 2,
            "min_beliefs": 1
        },
        {
            "input": "Where are the hotels in Manali?",
            "expected_intent": IntentType.RETRIEVAL,
            "min_rules": 0,
            "min_beliefs": 0
        },
        {
            "input": "Please scrape the documentation at docs.example.com",
            "expected_intent": IntentType.EXECUTION,
            "min_tasks": 1
        }
    ]

    for i, case in enumerate(test_cases):
        print(f"\n[Case {i+1}] Input: {case['input']}")
        start_time = time.time()
        intent = engine.process_turn(case['input'])
        latency = time.time() - start_time
        
        print(f"Detected Intent: {intent}")
        print(f"Latency: {latency:.2f}s")
        
        snapshot = engine.get_planes_snapshot()
        rules = snapshot.get(PlaneType.RULE, [])
        beliefs = snapshot.get(PlaneType.BELIEF, [])
        tasks = snapshot.get(PlaneType.EXECUTION, [])
        
        print(f"Rules Extracted: {len(rules)}")
        for r in rules: print(f"  - {r.content}")
        
        print(f"Beliefs Extracted: {len(beliefs)}")
        for b in beliefs: print(f"  - {b.content}")
        
        print(f"Tasks Extracted: {len(tasks)}")
        for t in tasks: print(f"  - {t.content}")

        # Assertions
        assert intent == case['expected_intent'], f"Intent Mismatch: Expected {case['expected_intent']}, got {intent}"
        assert latency < 15.0, f"Latency too high: {latency:.2f}s (Budget: 15s for local LLM)"
        
        if "min_rules" in case:
            assert len(rules) >= case['min_rules'], f"Rule extraction deficiency in Case {i+1}"
        if "min_beliefs" in case:
            assert len(beliefs) >= case['min_beliefs'], f"Belief extraction deficiency in Case {i+1}"
        if "min_tasks" in case:
            assert len(tasks) >= case['min_tasks'], f"Task extraction deficiency in Case {i+1}"

    print("\n[SUCCESS] Story 1.1 and 1.6 Verification Passed.")

if __name__ == "__main__":
    test_unified_semantic_upgrade()
