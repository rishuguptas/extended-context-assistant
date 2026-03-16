import pytest
import json
from unittest.mock import MagicMock, AsyncMock, patch
from tools.rlm_tools import RLMTools
from memory.schemas import ConversationEntry, PlaneType

@pytest.fixture
def mock_rlm():
    rlm = MagicMock()
    rlm.fetch_rules.return_value = {"rules": ["R1"]}
    rlm.fetch_beliefs.return_value = {"beliefs": ["B1"]}
    rlm.manager.get_entries.return_value = [
        ConversationEntry(role="user", content="Turn 1"),
        ConversationEntry(role="assistant", content="Turn 2")
    ]
    rlm.manager.storage_root = "/tmp"
    rlm.manager.session_id = "s1"
    rlm.manager.thread_id = "t1"
    return rlm

@pytest.fixture
def mock_intelligence():
    intel = MagicMock()
    intel.process_raw_content = AsyncMock(return_value={
        "distilled_facts": [{"entity": "E", "value": "V", "source": "S"}]
    })
    intel.promote_facts = AsyncMock()
    intel.distill_history = AsyncMock(return_value="Fact from history")
    intel.consolidate_history_findings = AsyncMock(return_value="Consolidated Answer")
    return intel

@pytest.fixture
def tools(mock_rlm, mock_intelligence):
    engine = MagicMock()
    engine.config = {"tavily_api_key": "test_key"}
    return RLMTools(mock_rlm, mock_intelligence, engine=engine)

@pytest.mark.asyncio
async def test_get_tool_definitions(tools):
    defs = tools.get_tool_definitions()
    assert len(defs) == 5
    assert any(d["function"]["name"] == "web_search" for d in defs)

@pytest.mark.asyncio
async def test_execute_query_planes(tools, mock_rlm):
    res = await tools.execute_tool("query_rule_plane", {"query": "q"})
    assert res == {"rules": ["R1"]}
    
    res = await tools.execute_tool("query_belief_plane", {"query": "q"})
    assert res == {"beliefs": ["B1"]}

@pytest.mark.asyncio
async def test_execute_web_search(tools):
    tools.search_manager.execute = AsyncMock(return_value=["hit1"])
    res = await tools.execute_tool("web_search", {"query": "apple"})
    assert res["status"] == "success"
    assert res["result"] == ["hit1"]

@pytest.mark.asyncio
async def test_execute_extract_web_content(tools, mock_intelligence):
    tools.extraction_provider.extract = AsyncMock(return_value=[
        {"url": "u1", "content": "raw content"}
    ])
    
    # Test with stringified URLs
    res = await tools.execute_tool("extract_web_content", {"urls": "['http://google.com']", "query": "q"})
    assert res["status"] == "success"
    assert len(res["results"]) == 1
    assert mock_intelligence.process_raw_content.called

@pytest.mark.asyncio
async def test_execute_deep_history_search(tools, mock_rlm, mock_intelligence):
    with patch("memory.archive_searcher.ArchiveSearcher") as mock_searcher:
        mock_searcher.return_value.search.return_value = [{"index": 0, "timestamp": 123}]
        
        # Mock entries
        mock_rlm.manager.get_entries.return_value = [
            ConversationEntry(role="user", content="Substantive text about Python", id="1")
        ]
        
        res = await tools.execute_tool("deep_history_search", {"query": "Python"})
        
        assert res["status"] == "success"
        assert "Consolidated Answer" in res["consolidated_answer"]
        assert tools.engine.set_transient_history_context.called

@pytest.mark.asyncio
async def test_tool_not_found(tools):
    res = await tools.execute_tool("non_existent", {})
    assert "error" in res
