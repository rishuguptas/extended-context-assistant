import pytest
import httpx
import json
from unittest.mock import AsyncMock, patch, MagicMock
from agents.llm_client import OpenAICompatibleClient, ReasoningClient, OllamaClient

@pytest.mark.asyncio
async def test_openai_compatible_client_chat_success():
    client = OpenAICompatibleClient(base_url="https://api.openai.com/v1", api_key="test-key", model="gpt-4")
    
    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "choices": [
            {
                "message": {"role": "assistant", "content": "Hello world"},
                "finish_reason": "stop"
            }
        ]
    }
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.return_value = mock_response
        
        result = await client.chat([{"role": "user", "content": "hi"}])
        
        assert result["message"]["content"] == "Hello world"
        assert result["done"] is True
        mock_post.assert_called_once()

@pytest.mark.asyncio
async def test_openai_compatible_client_chat_error():
    client = OpenAICompatibleClient(base_url="https://api.openai.com/v1", api_key="test-key", model="gpt-4")
    
    with patch("httpx.AsyncClient.post", new_callable=AsyncMock) as mock_post:
        mock_post.side_effect = Exception("Network error")
        
        with pytest.raises(Exception):
            await client.chat([{"role": "user", "content": "hi"}])

@pytest.mark.asyncio
async def test_reasoning_client_init_ollama():
    config = {"provider": "ollama", "model": "llama3"}
    reasoning = ReasoningClient(config)
    assert reasoning.provider == "ollama"
    assert isinstance(reasoning.client, OllamaClient)
    assert reasoning.client.model == "llama3"

@pytest.mark.asyncio
async def test_reasoning_client_init_github():
    config = {
        "provider": "github", 
        "model": "gpt-4o", 
        "base_url": "https://github.com/api", 
        "api_key": "gh_token"
    }
    reasoning = ReasoningClient(config)
    assert reasoning.provider == "github"
    assert isinstance(reasoning.client, OpenAICompatibleClient)
    assert reasoning.client.model == "gpt-4o"

@pytest.mark.asyncio
async def test_reasoning_client_embeddings_fallback():
    config = {
        "provider": "github",
        "model": "gpt-4o",
        "base_url": "https://github.com/api",
        "api_key": "gh_token"
    }
    reasoning = ReasoningClient(config)
    
    mock_embedding = [0.1, 0.2, 0.3]
    with patch.object(OllamaClient, "embeddings", new_callable=AsyncMock) as mock_emb:
        mock_emb.return_value = mock_embedding
        
        result = await reasoning.embeddings("test prompt")
        assert result == mock_embedding
        mock_emb.assert_called_once_with("test prompt")

@pytest.mark.asyncio
async def test_reasoning_client_embeddings_ollama():
    config = {"provider": "ollama", "model": "llama3"}
    reasoning = ReasoningClient(config)
    
    mock_embedding = [0.1, 0.2, 0.3]
    with patch.object(OllamaClient, "embeddings", new_callable=AsyncMock) as mock_emb:
        mock_emb.return_value = mock_embedding
        
        result = await reasoning.embeddings("test prompt")
        assert result == mock_embedding
        # Should be called once because reasoning.client IS local_ollama when provider="ollama"
        # Actually in __init__, self.client = self.local_ollama if provider == "ollama"
        mock_emb.assert_called()

@pytest.mark.asyncio
async def test_reasoning_client_generate_response():
    config = {"provider": "ollama", "model": "llama3"}
    reasoning = ReasoningClient(config)
    
    mock_chat = AsyncMock()
    mock_chat.return_value = {"message": {"content": "response content"}}
    reasoning.client.chat = mock_chat
    
    result = await reasoning.generate_response("system", "user")
    assert result == "response content"

@pytest.mark.asyncio
async def test_openrouter_provider():
    config = {
        "provider": "openrouter",
        "model": "anthropic/claude-3",
        "base_url": "https://openrouter.ai/api",
        "api_key": "or_token"
    }
    reasoning = ReasoningClient(config)
    assert reasoning.provider == "openrouter"
    assert isinstance(reasoning.client, OpenAICompatibleClient)

@pytest.mark.asyncio
async def test_invalid_provider():
    config = {"provider": "unknown"}
    with pytest.raises(ValueError, match="Unsupported LLM provider"):
        ReasoningClient(config)
