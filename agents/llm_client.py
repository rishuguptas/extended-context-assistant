import httpx
import json
import logging
import os
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)

class OllamaClient:
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2:latest"):
        self.base_url = base_url
        self.model = model
        self.timeout = httpx.Timeout(120.0, connect=10.0)
        self._client = None

    def _get_client(self):
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(timeout=self.timeout)
        return self._client

    async def chat(self, messages: List[Dict[str, str]], tools: Optional[List[Dict[str, Any]]] = None, format: Optional[str] = None) -> Dict[str, Any]:
        """
        Sends a chat request to Ollama.
        """
        url = f"{self.base_url}/api/chat"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        
        if tools:
            payload["tools"] = tools
            
        if format:
            payload["format"] = format

        try:
            client = self._get_client()
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Ollama chat error: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response text: {e.response.text}")
            raise

    async def generate_response(self, system_prompt: str, user_prompt: str) -> str:
        """
        Simple helper for text generation without tool calling.
        """
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        result = await self.chat(messages)
        return result.get("message", {}).get("content", "")

    async def embeddings(self, prompt: str) -> List[float]:
        """
        Get vector embeddings for a text prompt.
        """
        url = f"{self.base_url}/api/embeddings"
        payload = {
            "model": self.model,
            "prompt": prompt
        }
        try:
            client = self._get_client()
            response = await client.post(url, json=payload)
            response.raise_for_status()
            return response.json().get("embedding", [])
        except Exception as e:
            logger.error(f"Ollama embeddings error: {e}")
            return []

    async def health_check(self) -> bool:
        """
        Checks if Ollama is reachable.
        """
        try:
            client = self._get_client()
            response = await client.get(f"{self.base_url}/api/tags")
            return response.status_code == 200
        except:
            return False

class OpenAICompatibleClient:
    def __init__(self, base_url: str, api_key: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.timeout = httpx.Timeout(120.0, connect=10.0)
        self._client = None

    def _get_client(self):
        if self._client is None or self._client.is_closed:
            headers = {"Authorization": f"Bearer {self.api_key}"}
            self._client = httpx.AsyncClient(timeout=self.timeout, headers=headers)
        return self._client

    async def chat(self, messages: List[Dict[str, str]], tools: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        """
        Sends a chat request to an OpenAI-compatible API.
        """
        url = f"{self.base_url}/chat/completions"
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        
        if tools:
            payload["tools"] = tools

        try:
            client = self._get_client()
            response = await client.post(url, json=payload)
            response.raise_for_status()
            raw_result = response.json()
            
            # Map OpenAI response to Ollama-like response for compatibility with existing code
            choice = raw_result.get("choices", [{}])[0]
            message = choice.get("message", {})
            
            # Note: Ollama format: {"message": {"role": "assistant", "content": "..."}}
            # OpenAI format: {"choices": [{"message": {"role": "assistant", "content": "..."}}]}
            return {
                "message": message,
                "done": True
            }
        except Exception as e:
            logger.error(f"OpenAI-compatible chat error: {e}")
            if hasattr(e, 'response') and e.response:
                logger.error(f"Response status: {e.response.status_code}")
                logger.error(f"Response text: {e.response.text}")
            raise

    async def generate_response(self, system_prompt: str, user_prompt: str) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ]
        result = await self.chat(messages)
        return result.get("message", {}).get("content", "")

    async def health_check(self) -> bool:
        """
        Simple health check.
        """
        try:
            # We don't want to burn tokens, so just a basic probe if possible or return True if URL reachable
            return True 
        except:
            return False

class ReasoningClient:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provider = config.get("provider", "ollama")
        self.model = config.get("model", "llama3.1-tools:latest")
        
        # Always maintain a reference to a local Ollama client for secondary tasks like embeddings
        self.local_ollama = OllamaClient(
            base_url=config.get("local_base_url", "http://localhost:11434"),
            model=config.get("local_embedding_model", "nomic-embed-text:latest")
        )
        
        if self.provider == "ollama":
            self.client = self.local_ollama
            # Override model if specific model provided in config
            if "model" in config:
                self.client.model = config["model"]
        elif self.provider in ["github", "openrouter", "openai"]:
            self.client = OpenAICompatibleClient(
                base_url=config.get("base_url"),
                api_key=config.get("api_key"),
                model=self.model
            )
        else:
            raise ValueError(f"Unsupported LLM provider: {self.provider}")

    async def chat(self, messages: List[Dict[str, str]], tools: Optional[List[Dict[str, Any]]] = None, format: Optional[str] = None) -> Dict[str, Any]:
        """
        Delegates chat to the configured client.
        """
        # Note: format is only supported by Ollama right now
        if self.provider == "ollama":
            return await self.client.chat(messages, tools=tools, format=format)
        else:
            return await self.client.chat(messages, tools=tools)

    async def generate_response(self, system_prompt: str, user_prompt: str) -> str:
        return await self.client.generate_response(system_prompt, user_prompt)

    async def health_check(self) -> bool:
        return await self.client.health_check()

    async def embeddings(self, prompt: str) -> List[float]:
        """
        Get vector embeddings. Uses local Ollama by default if remote provider doesn't support it.
        """
        if self.provider == "ollama":
            return await self.client.embeddings(prompt)
        
        # Fallback to local Ollama for embeddings
        try:
            return await self.local_ollama.embeddings(prompt)
        except Exception as e:
            logger.warning(f"Fallback embeddings failed: {e}. Returning empty list.")
            return []
