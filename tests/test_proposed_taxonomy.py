"""
POC: Pattern-Based Rule Taxonomy Validator
Tests whether a smart pattern matcher can distinguish legitimate rules from anti-patterns.
"""

import re
from typing import List, Dict, Any

# Anti-patterns to reject
ANTI_PATTERNS = [
    r'^\{.*\}$',  # JSON objects
    r'^\[.*\]$',  # JSON arrays
    r'^(search|find|look for|get|fetch|query)\s',  # Task verbs
    r'^(how|what|where|when|why|who)\s',  # Question words
    r':\s*[^:]+\s+(and|or|but)\s+\w+:',  # Compound rules only (e.g., "city: X and dates: Y")
]

def is_valid_rule(rule_text: str) -> bool:
    """
    Pattern-based validator:
    - ACCEPT: Any 'key: value' format
    - REJECT: Anti-patterns (JSON, tasks, questions, compounds)
    """
    # Must contain a colon
    if ':' not in rule_text:
        return False
    
    # Check against anti-patterns
    for pattern in ANTI_PATTERNS:
        if re.match(pattern, rule_text.strip(), re.IGNORECASE):
            return False
    
    # Check if it's a valid key: value format
    parts = rule_text.split(':', 1)
    if len(parts) != 2:
        return False
    
    key = parts[0].strip()
    value = parts[1].strip()
    
    # Key should be alphanumeric with optional underscores/dashes
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_-]*$', key):
        return False
    
    # Value should not be empty
    if not value:
        return False
    
    return True

def test_validator():
    """
    Test the pattern-based validator with diverse examples.
    """
    
    test_cases = [
        # === SHOULD ACCEPT ===
        ("budget: 5000 rupees", True, "Simple budget constraint"),
        ("city: Manali", True, "Location constraint"),
        ("dates: 24-26 January", True, "Date range"),
        ("family_size: 4", True, "Numeric constraint"),
        ("kids_ages: 5 and 10", True, "Multi-value constraint"),
        ("preference:accommodation_type: homestays", True, "Nested preference"),
        ("preference:style: quaint", True, "Style preference"),
        ("project:domain: e-commerce", True, "Project domain"),
        ("user:expertise: intermediate Python", True, "User skill level"),
        ("language: English", True, "Language preference"),
        ("framework: React", True, "Tech stack"),
        
        # === SHOULD REJECT ===
        ('{"search": "hotels in Manali"}', False, "JSON object"),
        ('["Manali", "Goa", "Shimla"]', False, "JSON array"),
        ("search for hotels in Manali", False, "Search task"),
        ("find homestays under 5000", False, "Find task"),
        ("What is my budget?", False, "Question"),
        ("How many people are traveling?", False, "Question"),
        ("location: Manali and dates: Jan 24-26", False, "Compound with 'and'"),
        ("preference", False, "No colon"),
        (": empty key", False, "Empty key"),
        ("key:", False, "Empty value"),
        ("123invalid: value", False, "Key starts with number"),
        ("key with spaces: value", False, "Key contains spaces"),
    ]
    
    print("=" * 80)
    print("PATTERN-BASED RULE VALIDATOR - POC TEST RESULTS")
    print("=" * 80)
    
    passed = 0
    failed = 0
    
    for rule_text, expected, description in test_cases:
        result = is_valid_rule(rule_text)
        status = "✅ PASS" if result == expected else "❌ FAIL"
        
        if result == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"\n{status} | {description}")
        print(f"   Input: '{rule_text}'")
        print(f"   Expected: {expected}, Got: {result}")
    
    print("\n" + "=" * 80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("=" * 80)
    
    # Test with the actual Manali query extraction
    print("\n\n" + "=" * 80)
    print("REAL-WORLD SCENARIO: Manali Accommodation Query")
    print("=" * 80)
    
    manali_extracted_rules = [
        "budget: 5000 rupees",
        "city: Manali",
        "dates: 24-26 January",
        "family_size: 4 people",
        "kids_ages: 5 and 10",
        "preference:accommodation_type: homestays over hotels",
        "preference:style: quaint"
    ]
    
    print("\nQuery: 'help me find an accommodation under 5000 rupees in Manali for the 24-26 January'")
    print("       'for a family of four with kids aged 5 & 10, I prefer homestays over hotels, preferably quaint'\n")
    print("Extracted Rules (from SemanticExtractor):")
    
    accepted = []
    rejected = []
    
    for rule in manali_extracted_rules:
        is_valid = is_valid_rule(rule)
        if is_valid:
            accepted.append(rule)
            print(f"  ✅ ACCEPT: {rule}")
        else:
            rejected.append(rule)
            print(f"  ❌ REJECT: {rule}")
    
    print(f"\n📊 SUMMARY: {len(accepted)}/{len(manali_extracted_rules)} rules would be stored")
    
    if len(accepted) == len(manali_extracted_rules):
        print("✅ SUCCESS: All legitimate rules accepted!")
    else:
        print(f"⚠️  WARNING: {len(rejected)} legitimate rules rejected!")
        for r in rejected:
            print(f"     - {r}")

if __name__ == "__main__":
    test_validator()
