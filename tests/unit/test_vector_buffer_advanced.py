import pytest
import numpy as np
from unittest.mock import MagicMock, AsyncMock
from memory.vector_buffer import LightweightVectorBuffer

@pytest.fixture
def mock_client():
    client = MagicMock()
    # Return deterministic embeddings for testing similarity
    async def side_effect(text):
        if "apple" in text: return [1.0, 0.0, 0.0]
        if "orange" in text: return [0.0, 1.0, 0.0]
        return [0.5, 0.5, 0.0]
    client.embeddings = side_effect
    return client

@pytest.mark.asyncio
async def test_vector_buffer_add_and_query(mock_client):
    buffer = LightweightVectorBuffer(client=mock_client)
    
    await buffer.add_documents(
        chunks=["This is an apple", "This is an orange"],
        metadata=[{"fruit": "apple"}, {"fruit": "orange"}]
    )
    
    assert len(buffer.chunks) == 2
    
    # Query for apple
    results = await buffer.query("I want an apple", k=1)
    assert len(results) == 1
    assert results[0]["metadata"]["fruit"] == "apple"
    assert results[0]["score"] > 0.5

@pytest.mark.asyncio
async def test_vector_buffer_empty_search(mock_client):
    buffer = LightweightVectorBuffer(client=mock_client)
    results = await buffer.query("Anything")
    assert results == []

@pytest.mark.asyncio
async def test_vector_buffer_clear(mock_client):
    buffer = LightweightVectorBuffer(client=mock_client)
    await buffer.add_documents(["test"])
    buffer.clear()
    assert len(buffer.chunks) == 0
    assert len(buffer.embeddings) == 0

@pytest.mark.asyncio
async def test_vector_buffer_no_embedding_fallback(mock_client):
    # Mock client to return None for embeddings
    mock_client.embeddings = AsyncMock(return_value=None)
    buffer = LightweightVectorBuffer(client=mock_client)
    
    await buffer.add_documents(["fail"])
    assert len(buffer.chunks) == 0
    
    res = await buffer.query("fail")
    assert res == []

def test_similarity_search_math():
    buffer = LightweightVectorBuffer()
    # Manually inject embeddings
    buffer.embeddings = [np.array([1.0, 0.0]), np.array([0.0, 1.0])]
    buffer.chunks = ["A", "B"]
    buffer.metadata = [{}, {}]
    
    # Search for [1, 0]
    results = buffer.similarity_search([1.0, 0.0], k=2)
    assert results[0]["content"] == "A"
    assert results[0]["score"] == pytest.approx(1.0)
    assert results[1]["content"] == "B"
    assert results[1]["score"] == pytest.approx(0.0)
