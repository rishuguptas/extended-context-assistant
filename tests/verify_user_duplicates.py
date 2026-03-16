"""
Test the compound rule parser functionality
"""

# Mock rule parsing logic
import re

def parse_compound_rule(rule_text: str):
    """
    Intelligently parse compound rules into separate rules.
    Examples:
    - "location: Manali and dates: Jan 24-26" → ["location: Manali", "dates: Jan 24-26"]
    - "kids_ages: 5 and 10" → ["kids_ages: 5 and 10"] (single rule)
    """
    # Pattern: detect "key1: value1 and key2: value2"
    compound_pattern = r':\s*([^:]+)\s+(and|or|but)\s+(\w+)\s*:\s*(.+)'
    match = re.search(compound_pattern, rule_text, re.IGNORECASE)
    
    if match:
        # Extract components
        value1 = match.group(1).strip()
        connector = match.group(2)
        key2 = match.group(3)
        value2 = match.group(4).strip()
        
        # Get key1 from original rule
        key1 = rule_text.split(':', 1)[0].strip()
        
        print(f"✂️  SPLIT: '{rule_text}'")
        print(f"   → '{key1}: {value1}'")
        print(f"   → '{key2}: {value2}'")
        return [f"{key1}: {value1}", f"{key2}: {value2}"]
    
    # Not a compound rule - return as-is
    print(f"✅ KEEP: '{rule_text}' (not compound)")
    return [rule_text]

# Test cases
print("=" * 80)
print("COMPOUND RULE PARSER TEST")
print("=" * 80)

test_rules = [
    "location: Manali and dates: Jan 24-26",
    "kids_ages: 5 and 10",
    "budget: 5000 rupees",
    "city: Goa or city: Manali",
    "preference:style: quaint but preference:type: homestay"
]

for rule in test_rules:
    print(f"\nINPUT: {rule}")
    results = parse_compound_rule(rule)
    print(f"OUTPUT: {len(results)} rule(s)\n")

print("\n" + "=" * 80)
print("EXPECTED BEHAVIOR:")
print("- 'location: Manali and dates: Jan 24-26' → 2 rules (compound detected)")
print("- 'kids_ages: 5 and 10' → 1 rule (no second colon)")
print("- 'budget: 5000 rupees' → 1 rule (no 'and')")
print("=" * 80)
