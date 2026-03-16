import pytest
import json
from unittest.mock import MagicMock, patch, AsyncMock
from agents.llm_client import OllamaClient

@pytest.fixture
def ollama_client():
    return OllamaClient(base_url="http://mock:11434", model="test-model")

@pytest.mark.asyncio
async def test_chat_simple_response(ollama_client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value={
        "message": {
            "role": "assistant",
            "content": "Hello world"
        }
    })
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        result = await ollama_client.chat([{"role": "user", "content": "hi"}])
        
        assert result["message"]["content"] == "Hello world"

@pytest.mark.asyncio
async def test_chat_tool_call_parsing(ollama_client):
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json = MagicMock(return_value={
        "message": {
            "role": "assistant",
            "content": "",
            "tool_calls": [
                {
                    "function": {
                        "name": "web_search",
                        "arguments": {"query": "weather in London"}
                    }
                }
            ]
        }
    })
    mock_response.raise_for_status = MagicMock()
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        result = await ollama_client.chat([{"role": "user", "content": "weather?"}], tools=[{"name": "web_search"}])
        
        tool_calls = result["message"].get("tool_calls", [])
        assert len(tool_calls) == 1

@pytest.mark.asyncio
async def test_chat_error_handling(ollama_client):
    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.raise_for_status = MagicMock(side_effect=Exception("Ollama error 500"))
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        with pytest.raises(Exception) as excinfo:
            await ollama_client.chat([{"role": "user", "content": "hi"}])
        
        assert "Ollama error 500" in str(excinfo.value)

