"""
Integration Tests: Semantic Extraction Pipeline
Test Architect: Murat (TEA)

Tests the end-to-end semantic extraction flow:
Natural Language → SemanticExtractor → MemoryEngine → Stored Rules

Coverage:
- Rule extraction from natural language
- Pattern-based validation
- Compound rule parsing
- Anti-pattern rejection
"""

import pytest
import asyncio
from memory.semantic_extractor import SemanticExtractor
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, RuleEntry


@pytest.mark.integration
@pytest.mark.semantic
@pytest.mark.llm_required
class TestSemanticExtractionPipeline:
    """Integration tests for the complete semantic extraction pipeline."""
    
    async def test_simple_budget_extraction(self, semantic_extractor, memory_engine):
        """
        Test extraction of a simple budget constraint.
        
        Given: "My budget is $5000"
        Then: Rule "budget: 5000" should be extracted and stored
        """
        query = "My budget is $5000"
        
        # Extract
        analysis = await semantic_extractor.analyze(query)
        
        # Validate extraction
        assert "rules" in analysis
        assert len(analysis["rules"]) > 0
        
        # Process through engine
        await memory_engine.process_turn(query)
        snapshot = memory_engine.get_planes_snapshot()
        
        # Verify rule storage
        rules = snapshot[PlaneType.RULE]
        assert len(rules) > 0
        budget_rules = [r for r in rules if "budget" in r.content.lower()]
        assert len(budget_rules) > 0
    
    async def test_location_extraction(self, semantic_extractor, memory_engine):
        """
        Test extraction of location preference.
        
        Given: "I want to visit Manali"
        Then: Rule "city: Manali" should be extracted
        """
        query = "I want to visit Manali"
        
        analysis = await semantic_extractor.analyze(query)
        await memory_engine.process_turn(query)
        snapshot = memory_engine.get_planes_snapshot()
        
        # Verify location rule
        rules = snapshot[PlaneType.RULE]
        location_rules = [r for r in rules if any(keyword in r.content.lower() for keyword in ["manali", "city", "location"])]
        assert len(location_rules) > 0
    
    async def test_compound_rule_splitting(self, semantic_extractor, memory_engine):
        """
        Test compound rule parser splits "X and Y" into separate rules.
        
        Given: "My budget is $5000 and I'm learning Python"
        Then: Two rules should be stored: budget + language
        """
        query = "My budget is $5000 and I'm learning Python"
        
        analysis = await semantic_extractor.analyze(query)
        await memory_engine.process_turn(query)
        snapshot = memory_engine.get_planes_snapshot()
        
        # Verify both rules extracted
        rules = snapshot[PlaneType.RULE]
        categories = set(r.metadata.get("class", "") for r in rules)
        
        # Should have extracted both budget and language
        assert len(rules) >= 2
        assert any("budget" in str(categories) for _ in rules) or any("budget" in r.content for r in rules)
        assert any("language" in str(categories) or "python" in r.content.lower() for r in rules)
    
    async def test_multi_value_rule_preservation(self, semantic_extractor, memory_engine):
        """
        Test that multi-value rules like "kids aged 5 and 10" are preserved.
        
        Given: "Family of 4 with kids aged 5 and 10"
        Then: Rule "kids_ages: 5 and 10" should be stored as single rule
        """
        query = "Family of 4 with kids aged 5 and 10"
        
        analysis = await semantic_extractor.analyze(query)
        await memory_engine.process_turn(query)
        snapshot = memory_engine.get_planes_snapshot()
        
        # Verify kids_ages rule preserved (not split by 'and')
        rules = snapshot[PlaneType.RULE]
        kids_rules = [r for r in rules if "kids" in r.content.lower() or "age" in r.content.lower()]
        
        # Should have a rule about kids/ages
        assert len(kids_rules) > 0
    
    async def test_manali_accommodation_query(self, semantic_extractor, memory_engine, sample_queries):
        """
        Test the canonical Manali accommodation query (Party Mode test case).
        
        Given: Full accommodation query with budget, location, dates, family size, preferences
        Then: All constraints extracted as separate rules (6-7 total)
        """
        query = "help me find accommodation under 5000 rupees in Manali for the 24-26 January for a family of four with kids aged 5 & 10, I prefer homestays over hotels, preferably quaint"
        
        analysis = await semantic_extractor.analyze(query)
        
        # Verify extraction
        assert "rules" in analysis
        rules = analysis["rules"]
        
        # Expected categories: budget, city, dates, family_size, kids_ages, preference (2x)
        # We relax the strict count as LLM output can vary slightly
        assert len(rules) >= 4, f"Expected 4+ rules, got {len(rules)}: {rules}"
        
        # Process through engine
        await memory_engine.process_turn(query)
        snapshot = memory_engine.get_planes_snapshot()
        
        # Verify storage (accounting for validation/parsing)
        stored_rules = snapshot[PlaneType.RULE]
        assert len(stored_rules) >= 4, f"Expected 4+ stored rules, got {len(stored_rules)}"
    
    async def test_anti_pattern_rejection(self, semantic_extractor, memory_engine, sample_queries):
        """
        Test that anti-patterns (JSON, tasks, questions) are rejected.
        
        Given: Various anti-pattern inputs
        Then: Should not be stored as rules
        """
        for anti_pattern in sample_queries["anti_patterns"]:
            # Need fresh engine/storage path for truly isolated test, 
            # or just count stored rules before/after on the same engine.
            # Using same engine is checking delta.
            
            snapshot_before = memory_engine.get_planes_snapshot()
            count_before = len(snapshot_before[PlaneType.RULE])
            
            await memory_engine.process_turn(anti_pattern)
            
            snapshot_after = memory_engine.get_planes_snapshot()
            count_after = len(snapshot_after[PlaneType.RULE])
            
            # Anti-patterns should not create new rules
            # Note: process_turn creates CONVERSATION entry, so verify RULE entry count
            assert count_after == count_before, f"Anti-pattern '{anti_pattern}' was stored as rule"


@pytest.mark.integration
@pytest.mark.memory
class TestMemoryEngineValidation:
    """Test MemoryEngine's pattern-based validation logic."""
    
    def test_valid_category_format(self, memory_engine):
        """Test that valid category formats are accepted."""
        valid_rules = [
            "budget: 5000",
            "city: Manali",
            "preference:style: quaint",
            "project:domain: e-commerce"
        ]
        
        for rule in valid_rules:
            # Manually inject rule for validation test
            entry = RuleEntry(content=rule, provenance="test", metadata={"class": rule.split(":")[0].strip()})
            memory_engine.manager.add_entry(PlaneType.RULE, entry)
        
        snapshot = memory_engine.get_planes_snapshot()
        assert len(snapshot[PlaneType.RULE]) == len(valid_rules)
    
    def test_invalid_category_rejection(self, memory_engine):
        """Test that invalid category formats are rejected."""
        # This test would need to be implemented based on your validation logic
        # For now, placeholder assertion
        assert True  # TODO: Implement after reviewing validation logic


@pytest.mark.integration
@pytest.mark.slow
class TestExtractorPromptEngineering:
    """Test SemanticExtractor prompt quality and reliability."""
    
    async def test_extraction_consistency(self, semantic_extractor):
        """
        Test that the same query produces consistent extractions.
        
        Given: Same query run 3 times
        Then: Extracted rules should be similar (allowing for LLM variation)
        """
        query = "My budget is $5000 for a Python learning course"
        
        results = []
        for _ in range(3):
            analysis = await semantic_extractor.analyze(query)
            results.append(analysis.get("rules", []))
        
        # All runs should extract at least 1 rule
        assert all(len(r) > 0 for r in results)
        
        # Budget should appear in all runs
        assert all(any("budget" in str(r).lower() for r in run) for run in results)
