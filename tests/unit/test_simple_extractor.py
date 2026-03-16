import pytest
from memory.extractor import IntentClassifier, SimpleExtractor
from memory.schemas import IntentType, PlaneType

def test_intent_classification_logic():
    classifier = IntentClassifier()
    
    # Retrieval
    assert classifier.classify("What is the capital of France?") == IntentType.RETRIEVAL
    assert classifier.classify("Find me some hotels") == IntentType.RETRIEVAL
    assert classifier.classify("can you show me?") == IntentType.RETRIEVAL
    
    # Storage
    assert classifier.classify("rule: keep it simple") == IntentType.STORAGE
    assert classifier.classify("my budget is 500") == IntentType.STORAGE
    assert classifier.classify("I prefer coffee") == IntentType.STORAGE
    
    # Execution
    assert classifier.classify("perform a web search") == IntentType.EXECUTION
    assert classifier.classify("run the scan") == IntentType.EXECUTION
    
    # General
    assert classifier.classify("Hello there") == IntentType.GENERAL
    assert classifier.classify("The weather is nice") == IntentType.GENERAL

def test_simple_extraction_rules():
    extractor = SimpleExtractor()
    
    # Rule: Budget
    text = "My budget is $5,000"
    intent, result = extractor.extract(text)
    assert any("Budget: $5,000" in r.content for r in result[PlaneType.RULE])
    
    # Rule: Preference
    text = "I prefer homestays over hotels"
    _, result = extractor.extract(text)
    assert any("Preference: homestays over hotels" in r.content for r in result[PlaneType.RULE])
    
    # Rule: Preferably
    text = "preferably quaint"
    _, result = extractor.extract(text)
    assert any("Preference: quaint" in r.content for r in result[PlaneType.RULE])
    
    # Rule: Date Constraint
    text = "for the 24-26 January"
    _, result = extractor.extract(text)
    assert any("Date Constraint: 24-26 January" in r.content for r in result[PlaneType.RULE])

def test_simple_extraction_beliefs_tasks():
    extractor = SimpleExtractor()
    
    # Belief
    text = "fact: The user is in London"
    _, result = extractor.extract(text)
    assert result[PlaneType.BELIEF][0].content == "The user is in London"
    
    # Task
    text = "perform a web search for apple stocks"
    _, result = extractor.extract(text)
    assert "apple stocks" in result[PlaneType.EXECUTION][0].content
    assert result[PlaneType.EXECUTION][0].goal == "a web search for apple stocks"

def test_simple_extraction_csv_belief():
    extractor = SimpleExtractor()
    _, result = extractor.extract("working with a CSV file")
    assert result[PlaneType.BELIEF][0].content == "CSV file"
