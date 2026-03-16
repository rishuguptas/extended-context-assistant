import pytest
import unittest.mock as mock
from agents.manus_agent import ManusAgent
from agents.llm_client import OllamaClient
from memory.engine import MemoryEngine

@pytest.mark.asyncio
async def test_manus_agent_citation_logic_mocked():
    # Setup
    llm = mock.Mock(spec=OllamaClient)
    llm.model = "llama3.2:latest"
    memory = MemoryEngine()
    agent = ManusAgent(memory, llm)
    
    # Mock LLM Turn 1: Call web_search
    llm.chat = mock.AsyncMock(side_effect=[
        {
            "message": {
                "role": "assistant",
                "content": "I will search for NVIDIA.",
                "tool_calls": [
                    {
                        "id": "call_1",
                        "function": {
                            "name": "web_search",
                            "arguments": {"query": "NVIDIA"}
                        }
                    }
                ]
            },
            "done": True
        },
        # Mock LLM Turn 2: Final response with citation
        {
            "message": {
                "role": "assistant",
                "content": "NVIDIA is a tech company [1].",
                "tool_calls": []
            },
            "done": True
        }
    ])
    
    # Mock Tool Execution Result
    memory.tools.execute_tool = mock.AsyncMock(return_value={
        "status": "success",
        "result": [
            {"url": "https://nvidia.com", "title": "NVIDIA Official"}
        ]
    })
    
    # RUN
    response = await agent.chat("Tell me about NVIDIA")
    
    # Verify citations registered
    assert agent.citations.get_url_for_index(1) == "https://nvidia.com"
    
    # Verify final response contains reference list and hyperlinked inline citation
    assert "https://nvidia.com" in response["response"]
    assert "### Sources" in response["response"]
    assert "1. [NVIDIA Official](https://nvidia.com)" in response["response"]
    assert "[[1]](https://nvidia.com)" in response["response"]
    
    print("MOCKED INTEGRATION TEST PASSED!")

if __name__ == "__main__":
    import asyncio
    asyncio.run(test_manus_agent_citation_logic_mocked())
