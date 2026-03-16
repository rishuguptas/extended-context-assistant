import pytest
import json
from unittest.mock import MagicMock, AsyncMock, patch
from agents.manus_agent import ManusAgent
from memory.schemas import IntentType, PlaneType, ConversationEntry

@pytest.fixture
def mock_memory():
    # Complex mock for MemoryEngine
    memory = MagicMock()
    memory.process_turn = AsyncMock(return_value=[IntentType.GENERAL])
    memory.manager.get_entries.return_value = []
    memory.get_contextual_prompt_prefix.return_value = "Prefix"
    memory.tools.get_tool_definitions.return_value = []
    memory.tools.execute_tool = AsyncMock(return_value={"status": "success", "result": []})
    memory.extractor.analyze = AsyncMock(return_value={"intent": ["GENERAL"], "rules": [], "beliefs": [], "tasks": []})
    memory.extractor.extract_intents = AsyncMock(return_value=[IntentType.GENERAL])
    memory.auditor.audit_entry.return_value = "verified"
    return memory

@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.chat = AsyncMock(return_value={
        "message": {
            "role": "assistant",
            "content": "Final Answer"
        }
    })
    llm.model = "test-model"
    return llm

@pytest.fixture
def agent(mock_memory, mock_llm):
    return ManusAgent(mock_memory, mock_llm)

@pytest.mark.asyncio
async def test_chat_simple_loop(agent, mock_llm):
    # Turn 1: Assistant gives final answer directly
    result = await agent.chat("Hello")
    assert result["response"] == "Final Answer"
    assert result["metadata"]["turns"] == 1

@pytest.mark.asyncio
async def test_chat_with_tool_call(agent, mock_llm, mock_memory):
    # Turn 1: LLM calls a tool
    mock_llm.chat.side_effect = [
        {
            "message": {
                "role": "assistant",
                "content": "Searching...",
                "tool_calls": [{"id": "1", "function": {"name": "web_search", "arguments": {"query": "test"}}}]
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Final Answer after search"
            }
        }
    ]
    
    result = await agent.chat("Search for test")
    assert result["metadata"]["turns"] == 2
    assert "Final Answer after search" in result["response"]
    assert mock_memory.tools.execute_tool.called

@pytest.mark.asyncio
async def test_chat_steering_logic(agent, mock_llm, mock_memory):
    # Turn 1-2: LLM claims facts but no tools used and intent is RESEARCH
    mock_memory.process_turn.return_value = [IntentType.RESEARCH]
    mock_llm.chat.side_effect = [
        {
            "message": {
                "role": "assistant", 
                "content": "I've found that London is a city." # Claims fact
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "I've found that Paris is beautiful." # Still claiming
            }
        },
        {
            "message": {
                "role": "assistant",
                "content": "Final Answer"
            }
        }
    ]
    
    result = await agent.chat("Tell me about London")
    assert result["metadata"]["turns"] == 3
    
    # Check if steering message was added to history in any subsequent call
    found_steering = False
    for call in mock_llm.chat.call_args_list:
        hist = call[0][0]
        if any("SAFETY GAP" in str(msg.get("content")) for msg in hist):
            found_steering = True
            break
    assert found_steering

@pytest.mark.asyncio
async def test_chat_smart_retry(agent, mock_llm, mock_memory):
    # Setup history for backtracking
    mock_memory.process_turn.return_value = [IntentType.META]
    mock_memory.manager.get_entries.return_value = [
        ConversationEntry(role="user", content="Substantive request about Python")
    ]
    
    await agent.chat("retry")
    
    # Verify backtracking found context in any call's history
    found_context = False
    for call in mock_llm.chat.call_args_list:
        hist = call[0][0]
        if any("Substantive request about Python" in str(msg.get("content")) for msg in hist):
            found_context = True
            break
    assert found_context

@pytest.mark.asyncio
async def test_consolidate_discoveries(agent, mock_memory):
    # Setup analysis with beliefs
    mock_memory.extractor.analyze.return_value = {
        "beliefs": ["London is huge", "Paris is old"],
        "intent": ["GENERAL"]
    }
    
    history = [
        {"role": "user", "content": "Tell me facts"},
        {"role": "assistant", "content": "London is huge. Paris is old.", "tool_calls": [{"function": {"name": "web_search"}}]},
        {"role": "tool", "content": '{"result": "evidence"}'}
    ]
    
    await agent._consolidate_discoveries("London is huge. Paris is old.", history)
    
    # Should result in 2 add_entry calls for BeliefPlane
    assert mock_memory.manager.add_entry.call_count >= 2
    # Verify provenance was set
    call_args = mock_memory.manager.add_entry.call_args_list[0][0]
    belief = call_args[1]
    assert "Consolidated from tools" in belief.provenance


@pytest.mark.asyncio
async def test_chat_error_resilience(agent, mock_llm):
    mock_llm.chat.side_effect = Exception("LLM Down")
    
    result = await agent.chat("test")
    assert "I encountered an error" in result["response"]
    assert result["metadata"]["error"] == "LLM Down"

@pytest.mark.asyncio
async def test_chat_max_turns_timeout(agent, mock_llm):
    agent.max_turns = 2
    # LLM keeps calling tools infinitely
    mock_llm.chat.return_value = {
        "message": {
            "role": "assistant",
            "content": "Still thinking...",
            "tool_calls": [{"id": "loop", "function": {"name": "thinking", "arguments": {}}}]
        }
    }
    
    result = await agent.chat("loop")
    assert result["metadata"]["error"] == "MAX_TURNS_EXCEEDED"

def test_register_citation_sources(agent):
    # Test web_search URL extraction
    agent._register_citation_sources("web_search", {"result": [{"url": "https://test.com"}]})
    assert "https://test.com" in agent.citations._url_to_index
    
    # Test extract_web_content URL extraction
    agent._register_citation_sources("extract_web_content", {"results": [{"source": "https://source.com"}]})
    assert "https://source.com" in agent.citations._url_to_index
