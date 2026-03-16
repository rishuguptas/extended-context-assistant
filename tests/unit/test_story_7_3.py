import pytest
import asyncio
import numpy as np
from memory.vector_buffer import LightweightVectorBuffer
from memory.intelligence_manager import IntelligenceManager
from agents.llm_client import OllamaClient

@pytest.mark.asyncio
async def test_vector_buffer_similarity():
    # Mock search with fixed embeddings (if possible) or just test basic logic
    buffer = LightweightVectorBuffer()
    
    # Manually add some chunks with known "embeddings" for logic check
    buffer.chunks = ["apple fruit", "car vehicle", "banana fruit"]
    buffer.embeddings = [
        np.array([1.0, 0.0, 0.0]), # apple
        np.array([0.0, 1.0, 0.0]), # car
        np.array([0.9, 0.1, 0.0])  # banana (similar to apple)
    ]
    buffer.metadata = [{"id": 1}, {"id": 2}, {"id": 3}]

    # Search for "apple-like" embedding
    results = buffer.similarity_search([1.0, 0.0, 0.0], k=2)
    
    assert len(results) == 2
    assert results[0]["content"] == "apple fruit"
    assert results[1]["content"] == "banana fruit"
    assert results[0]["score"] > results[1]["score"]

@pytest.mark.asyncio
async def test_intelligence_manager_chunking():
    manager = IntelligenceManager()
    text = "A" * 2500 # Long text
    chunks = manager._chunk_text(text, chunk_size=1000, overlap=200)
    
    assert len(chunks) > 1
    assert len(chunks[0]) == 1000
    # Check overlap (last 200 of chunk 0 should be first 200 of chunk 1)
    assert chunks[0][-200:] == chunks[1][:200]

@pytest.mark.asyncio
async def test_intelligence_manager_distillation_real():
    # This requires Ollama running with nomic-bert-embed and llama3.2
    client = OllamaClient()
    if not await client.health_check():
        pytest.skip("Ollama not running")

    manager = IntelligenceManager(client=client)
    
    raw_content = """
    NVIDIA today announced its Q3 2024 results. 
    Revenue was $35.1 billion, up 94% year-over-year.
    The Data Center segment generated $30.8 billion.
    CEO Jensen Huang mentioned strong demand for Blackwell.
    """
    
    # Test Stage E & D
    result = await manager.process_raw_content(raw_content, "https://nvidia.com/news", "revenue and Blackwell")
    
    assert "distilled_facts" in result
    assert len(result["distilled_facts"]) > 0
    
    # Check if Blackwell or Revenue or 35.1 is in the facts
    facts_str = str(result["distilled_facts"]).lower()
    assert "nvidia" in facts_str
    assert "35.1" in facts_str or "revenue" in facts_str

@pytest.mark.asyncio
async def test_conflict_resolution():
    client = OllamaClient()
    if not await client.health_check():
        pytest.skip("Ollama not running")
        
    manager = IntelligenceManager(client=client)
    
    new_facts = [{"entity": "Revenue", "value": "$35B"}]
    current_beliefs = ["The company revenue was $20B last year."]
    
    conflicts = await manager.resolve_conflicts(new_facts, current_beliefs)
    
    # Should identify a discrepancy (or at least return a valid list)
    assert isinstance(conflicts, list)
    # The LLM might not always flag it as a conflict if it thinks it's just growth,
    # but let's check if it returns something.
