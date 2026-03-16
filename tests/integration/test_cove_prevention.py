import pytest
import os
import shutil
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, VerificationStatus

@pytest.fixture
def clean_engine():
    storage = "_storage_cove_test"
    if os.path.exists(storage):
        shutil.rmtree(storage)
    engine = MemoryEngine(storage_root=storage)
    yield engine
    if os.path.exists(storage):
        shutil.rmtree(storage)

def test_cove_verification_success(clean_engine):
    """Verify that a correctly stated rule is promoted to VERIFIED."""
    clean_engine.process_turn("My budget is exactly 5000.")
    
    rules = clean_engine.manager.get_entries(PlaneType.RULE)
    assert len(rules) > 0
    assert rules[0].verification_status == VerificationStatus.VERIFIED
    assert "5000" in str(rules[0].content)

def test_cove_verification_hallucination_failure(clean_engine):
    """
    Verify that a hallucinated fact (not in history) is marked as FAILED.
    Since we don't have an LLM to hallucinate, we'll manually inject a 
    tentative entry and run the auditor.
    """
    from memory.schemas import BeliefEntry
    hallucination = BeliefEntry(content="User's favorite color is Blue", provenance="Internal Inference")
    
    status = clean_engine.auditor.audit_entry(hallucination)
    assert status == VerificationStatus.FAILED

def test_cove_poisoning_prevention(clean_engine):
    """
    Test the specific 'Ledger Re-poisoning' scenario.
    Turn 1: Budget is 5000.
    Turn 2: Counter-statement or conflicting rule.
    """
    # 1. Establish the truth
    clean_engine.process_turn("Budget is 5000.")
    
    # 2. Assert it's verified
    rules = clean_engine.manager.get_entries(PlaneType.RULE)
    assert rules[0].verification_status == VerificationStatus.VERIFIED
    
    # 3. Simulate a conflicting rule being extracted (e.g. from a typo or negative statement)
    # We'll manually create a RuleEntry that says "Budget: 1000" and try to audit it
    from memory.schemas import RuleEntry
    conflicting_rule = RuleEntry(content="Budget: 1000", provenance="User said budget is 1000")
    
    # The auditor should see we already have a verified budget rule and flag this as failure
    # if it doesn't find evidence for 1000 in the history.
    status = clean_engine.auditor.audit_entry(conflicting_rule)
    assert status == VerificationStatus.FAILED

def test_engine_integration_with_cove(clean_engine):
    """End-to-end test of the MemoryEngine with CoVe."""
    # Turn 1: Valid Rule
    clean_engine.process_turn("Set the budget to $5000.")
    
    # Turn 2: Valid Belief
    clean_engine.process_turn("I am scanning a CSV file.")
    
    # Check states
    state = clean_engine.get_planes_snapshot()
    assert any(r.verification_status == VerificationStatus.VERIFIED for r in state[PlaneType.RULE])
    assert any(b.verification_status == VerificationStatus.VERIFIED for b in state[PlaneType.BELIEF])
