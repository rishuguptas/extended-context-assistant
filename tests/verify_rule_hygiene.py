import asyncio
import logging
import sys
import os

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from memory.engine import MemoryEngine
from memory.schemas import PlaneType

async def verify_rule_hygiene():
    logging.basicConfig(level=logging.INFO)
    logger = logging.getLogger(__name__)
    
    # Initialize Engine
    engine = MemoryEngine(storage_root="_storage_test", session_id="rule_hygiene", thread_id="main")
    
    # Mock analysis with both valid and malformed rules
    mock_analysis = {
        "intent": ["STORAGE"],
        "rules": [
            "budget: 5k",                                      # Valid
            "preference:style: minimalist",                   # Valid
            "{'type': 'search criteria', 'query': 'foo'}",    # Malformed (Task)
            "I want it to look good"                           # Malformed (No category)
        ],
        "beliefs": [],
        "tasks": []
    }
    
    # We need to mock the extractor or bypass it to inject the mock analysis
    # For a direct test of the engine logic:
    print("\n--- TEST: Injecting Rules directly into process_turn logic flow ---\n")
    
    # Manually run the processing logic for rules
    rule_taxonomy = ["budget", "preference:language", "preference:framework", "preference:style", "preference"]
    accepted = 0
    rejected = 0
    
    for rule_text in mock_analysis["rules"]:
        category = None
        for t_cat in rule_taxonomy:
            if rule_text.lower().startswith(t_cat + ":"):
                category = t_cat
                break
        
        if category:
            print(f"PASS: Accepted valid rule: {rule_text}")
            accepted += 1
        else:
            print(f"FAIL (Simulated): Rejected rule: {rule_text}")
            rejected += 1
            
    # Now verify the actual engine behavior
    # We'll use a subclass or just mock the extractor
    from unittest.mock import AsyncMock
    engine.extractor.analyze = AsyncMock(return_value=mock_analysis)
    
    await engine.process_turn("Triggering rule check")
    
    rules_in_plane = engine.manager.get_entries(PlaneType.RULE)
    print(f"\nRules found in Rule Plane: {len(rules_in_plane)}")
    for r in rules_in_plane:
        print(f" - {r.content}")
        
    assert len(rules_in_plane) == 2, f"Expected 2 rules, found {len(rules_in_plane)}"
    assert all(":" in r.content for r in rules_in_plane), "All rules should have categories"
    
    print("\n--- RESULTS ---\n")
    print("SUCCESS: Rule hygiene enforced. Malformed/non-canonical rules rejected.")

if __name__ == "__main__":
    asyncio.run(verify_rule_hygiene())
