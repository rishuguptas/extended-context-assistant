import pytest
import os
import json
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.engine import MemoryEngine

@pytest.mark.asyncio
async def test_manus_agent_citations_integrated():
    # Setup
    os.environ["OLLAMA_HOST"] = "http://localhost:11434"
    llm = OllamaClient(model="llama3.2:latest")
    memory = MemoryEngine()
    agent = ManusAgent(memory, llm)
    
    # We will mock the search tool result to contain a URL
    # And then ask a question that triggers the synthesis
    
    # Since we want to test the REAct loop's integration with CitationManager:
    # 1. Register a mock URL manually to see if it shows up in system prompt or references
    # 2. Or let the agent run a real search (preferred if Ollama is up)
    
    # Let's try a query that definitely needs fresh info and explicitly tells it to search
    query = "PLEASE CALL THE web_search TOOL EXPLICITLY. What is the current version and release date of the latest NVIDIA drivers?"
    
    # We expect the agent to:
    # 1. Call web_search
    # 2. Register the URLs
    # 3. Use [1] in response
    # 4. Append ### Sources
    
    response = await agent.chat(query)
    
    print(f"Agent Response: {response['response']}")
    print(f"Registered URLs: {list(agent.citations._url_to_index.keys())}")
    
    # Assertions
    assert agent.citations._next_index > 1, f"Should have registered at least one source. Turns: {response['metadata']['turns']}"
    assert "### Sources" in response["response"], "Response should contain Sources section"
    assert "[1]" in response["response"] or "[2]" in response["response"], "Should have inline citation"

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_manus_agent_citations_integrated())
