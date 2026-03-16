"""
END-TO-END POC: Natural Language → Extraction → Validation → Storage
Tests the full pipeline from user queries to stored rules.
"""

import asyncio
import sys
import os

# Add parent directory to path to import project modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from memory.semantic_extractor import SemanticExtractor
from agents.llm_client import OllamaClient

# Pattern validator from previous POC
import re

ANTI_PATTERNS = [
    r'^\{.*\}$',  # JSON objects
    r'^\[.*\]$',  # JSON arrays
    r'^(search|find|look for|get|fetch|query)\s',  # Task verbs
    r'^(how|what|where|when|why|who)\s',  # Question words
    r'.*\s(and|or|but)\s.*',  # Complex compound sentences (to be refined)
]

def is_valid_rule(rule_text: str) -> bool:
    """Pattern-based validator"""
    if ':' not in rule_text:
        return False
    
    # Updated anti-patterns with surgical compound rule detection
    anti_patterns = [
        r'^\{.*\}$',  # JSON objects
        r'^\[.*\]$',  # JSON arrays
        r'^(search|find|look for|get|fetch|query)\s',  # Task verbs
        r'^(how|what|where|when|why|who)\s',  # Question words
        r':\s*[^:]+\s+(and|or|but)\s+\w+:',  # Compound rules only
    ]
    
    for pattern in anti_patterns:
        if re.match(pattern, rule_text.strip(), re.IGNORECASE):
            return False
    
    parts = rule_text.split(':', 1)
    if len(parts) != 2:
        return False
    
    key = parts[0].strip()
    value = parts[1].strip()
    
    if not re.match(r'^[a-zA-Z][a-zA-Z0-9_:-]*$', key):
        return False
    
    if not value:
        return False
    
    return True

async def test_end_to_end():
    """
    End-to-end test with real SemanticExtractor
    """
    
    print("=" * 80)
    print("END-TO-END POC: Natural Language → Extraction → Validation")
    print("=" * 80)
    
    # Test cases: Natural language queries with expected categories
    test_queries = [
        {
            "query": "help me find accommodation under 5000 rupees in Manali for the 24-26 January for a family of four with kids aged 5 & 10, I prefer homestays over hotels, preferably quaint",
            "expected_categories": ["budget", "city", "dates", "family_size", "kids_ages", "preference"]
        },
        {
            "query": "I'm learning Python and my budget is $500 for online courses",
            "expected_categories": ["budget", "language", "project"]
        },
        {
            "query": "Find me React tutorials for a beginner web developer",
            "expected_categories": ["framework", "user"]
        },
        {
            "query": "My team size is 5 people and we prefer agile methodology for our e-commerce project",
            "expected_categories": ["team_size", "preference", "project"]
        }
    ]
    
    for i, test_case in enumerate(test_queries, 1):
        print(f"\n{'=' * 80}")
        print(f"TEST CASE {i}")
        print(f"{'=' * 80}")
        print(f"Query: \"{test_case['query']}\"\n")
        
        try:
            # CRITICAL: Create fresh extractor instance per test case to prevent conversation contamination
            print("📥 STEP 1: Initializing Fresh SemanticExtractor")
            print("-" * 80)
            try:
                client = OllamaClient(base_url="http://localhost:11434", model="llama3.2:latest")
                extractor = SemanticExtractor(client=client)
                print("✅ Fresh extractor created\n")
            except Exception as e:
                print(f"❌ Failed to initialize extractor: {e}")
                continue
            
            # Step 1: Extraction
            print("📥 STEP 2: Semantic Extraction (via LLM)")
            print("-" * 80)
            analysis = await extractor.analyze(test_case['query'])
            
            print(f"Intents: {analysis.get('intent', [])}")
            print(f"Tasks: {analysis.get('tasks', [])}")
            print(f"Beliefs: {analysis.get('beliefs', [])}")
            print(f"Rules Extracted: {len(analysis.get('rules', []))}")
            
            for rule in analysis.get('rules', []):
                print(f"  - {rule}")
            
            # Step 2: Validation
            print(f"\n✅ STEP 2: Pattern Validation")
            print("-" * 80)
            
            accepted_rules = []
            rejected_rules = []
            
            for rule in analysis.get('rules', []):
                if is_valid_rule(rule):
                    accepted_rules.append(rule)
                    print(f"  ✅ ACCEPT: {rule}")
                else:
                    rejected_rules.append(rule)
                    print(f"  ❌ REJECT: {rule}")
            
            # Step 3: Summary
            print(f"\n📊 STEP 3: Storage Summary")
            print("-" * 80)
            print(f"Total Extracted: {len(analysis.get('rules', []))}")
            print(f"Accepted: {len(accepted_rules)}")
            print(f"Rejected: {len(rejected_rules)}")
            
            if rejected_rules:
                print(f"\n⚠️  Lost Rules:")
                for r in rejected_rules:
                    print(f"   - {r}")
            
            # Step 4: Category Coverage
            print(f"\n🔍 STEP 4: Category Coverage Analysis")
            print("-" * 80)
            extracted_categories = set()
            for rule in accepted_rules:
                if ':' in rule:
                    category = rule.split(':', 1)[0].strip()
                    # Handle nested categories like preference:style -> preference
                    root_category = category.split(':')[0]
                    extracted_categories.add(root_category)
            
            expected_set = set(test_case['expected_categories'])
            coverage = len(extracted_categories.intersection(expected_set)) / len(expected_set) * 100 if expected_set else 0
            
            print(f"Expected Categories: {sorted(expected_set)}")
            print(f"Extracted Categories: {sorted(extracted_categories)}")
            print(f"Coverage: {coverage:.1f}%")
            
            if coverage < 100:
                missing = expected_set - extracted_categories
                print(f"❌ Missing: {sorted(missing)}")
            
        except Exception as e:
            print(f"❌ ERROR in test case {i}: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("END-TO-END POC COMPLETE")
    print("=" * 80)

if __name__ == "__main__":
    asyncio.run(test_end_to_end())
