import pytest
import json
from unittest.mock import AsyncMock, patch, MagicMock
from memory.semantic_extractor import SemanticExtractor
from memory.schemas import IntentType

@pytest.mark.asyncio
async def test_semantic_extractor_analyze_success():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    
    mock_response = {
        "message": {
            "content": json.dumps({
                "intent": ["STORAGE", "RESEARCH"],
                "rules": ["budget: 5000"],
                "beliefs": ["city: Manali"],
                "tasks": ["Find hotels"]
            })
        }
    }
    client.chat = AsyncMock(return_value=mock_response)
    
    result = await extractor.analyze("Extract some info")
    
    assert "STORAGE" in result["intent"]
    assert "RESEARCH" in result["intent"]
    assert result["rules"] == ["budget: 5000"]
    assert result["beliefs"] == ["city: Manali"]
    assert result["tasks"] == ["Find hotels"]

@pytest.mark.asyncio
async def test_semantic_extractor_analyze_with_markdown():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    
    # Test markdown fence handling
    mock_content = "Here is the result:\n```json\n{\"intent\": [\"GENERAL\"], \"rules\": [], \"beliefs\": [], \"tasks\": []}\n```\nHope it helps!"
    mock_response = {"message": {"content": mock_content}}
    client.chat = AsyncMock(return_value=mock_response)
    
    result = await extractor.analyze("Markdown test")
    assert result["intent"] == ["GENERAL"]

@pytest.mark.asyncio
async def test_semantic_extractor_truncation():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    
    long_text = "A" * 3000
    mock_response = {"message": {"content": "{\"intent\": [\"GENERAL\"]}"}}
    client.chat = AsyncMock(return_value=mock_response)
    
    with patch("memory.semantic_extractor.logger") as mock_logger:
        await extractor.analyze(long_text)
        # Check if truncation was logged
        mock_logger.info.assert_any_call("Input truncated for semantic extraction: 3000 -> 2021 chars")

@pytest.mark.asyncio
async def test_semantic_extractor_extract_intents():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    
    # Mock analyze result
    mock_analyze = {
        "intent": ["STORAGE", "RESEARCH", "UNKNOWN_XYZ"],
        "rules": [],
        "beliefs": [],
        "tasks": []
    }
    
    with patch.object(extractor, "analyze", new_callable=AsyncMock) as mock_an:
        mock_an.return_value = mock_analyze
        
        intents = await extractor.extract_intents("Test query")
        
        assert IntentType.STORAGE in intents
        assert IntentType.RESEARCH in intents
        assert IntentType.GENERAL in intents # For UNKNOWN_XYZ
        assert len(intents) == 3

@pytest.mark.asyncio
async def test_semantic_extractor_analyze_failure():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    client.chat = AsyncMock(side_effect=Exception("LLM down"))
    
    result = await extractor.analyze("fail test")
    assert result["intent"] == "GENERAL"
    assert result["rules"] == []

@pytest.mark.asyncio
async def test_extract_intents_exception():
    client = MagicMock()
    extractor = SemanticExtractor(client=client)
    
    with patch.object(extractor, "analyze", side_effect=Exception("Critical fail")):
        intents = await extractor.extract_intents("fail test")
        assert intents == [IntentType.GENERAL]
