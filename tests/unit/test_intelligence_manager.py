import pytest
import json
from unittest.mock import MagicMock, AsyncMock, patch
from memory.intelligence_manager import IntelligenceManager

@pytest.fixture
def mock_llm():
    llm = MagicMock()
    llm.chat = AsyncMock(return_value={
        "message": {
            "role": "assistant",
            "content": json.dumps([{"entity": "Revenue", "value": "10B", "source": "test.com"}])
        }
    })
    return llm

@pytest.fixture
def manager(mock_llm):
    # Mock vector buffer to avoid real embeddings
    with patch("memory.intelligence_manager.LightweightVectorBuffer") as mock_vbuf:
        mock_vbuf.return_value.add_documents = AsyncMock()
        mock_vbuf.return_value.query = AsyncMock(return_value=[{"content": "Relevant Chunk", "metadata": {}}])
        return IntelligenceManager(client=mock_llm)

@pytest.mark.asyncio
async def test_process_raw_content(manager, mock_llm):
    result = await manager.process_raw_content("long text content", "test.com", "What is revenue?")
    assert result["source"] == "test.com"
    assert "distilled_facts" in result
    assert result["distilled_facts"][0]["value"] == "10B"

@pytest.mark.asyncio
async def test_distill_facts_json_cleanup(manager, mock_llm):
    # Test with markdown wrapper
    mock_llm.chat.return_value = {
        "message": {"content": "```json\n[{\"data\": \"hit\"}]\n```"}
    }
    facts = await manager._distill_facts("context", "source")
    assert facts[0]["data"] == "hit"

@pytest.mark.asyncio
async def test_resolve_conflicts(manager, mock_llm):
    mock_llm.chat.return_value = {
        "message": {"content": json.dumps([{"entity": "Price", "conflict": True}])}
    }
    conflicts = await manager.resolve_conflicts([{"entity": "Price"}], ["Price is $5"])
    assert conflicts[0]["entity"] == "Price"

@pytest.mark.asyncio
async def test_promote_facts(manager, mock_llm):
    memory_engine = MagicMock()
    memory_engine.manager.get_entries.return_value = []
    
    # Mock no conflicts
    manager.resolve_conflicts = AsyncMock(return_value=[])
    
    facts = [{"entity": "E", "value": "V", "source": "S"}]
    await manager.promote_facts(facts, memory_engine)
    
    assert memory_engine.manager.add_entry.called
    belief = memory_engine.manager.add_entry.call_args[0][1]
    assert belief.content == "E: V"

@pytest.mark.asyncio
async def test_history_distillation(manager, mock_llm):
    mock_llm.chat.return_value = {"message": {"content": "Found history fact"}}
    res = await manager.distill_history("history text", "query")
    assert res == "Found history fact"
    
    mock_llm.chat.return_value = {"message": {"content": "Consolidated answer"}}
    findings = [{"extracted_fact": "f1", "original_turn": "t1"}]
    res = await manager.consolidate_history_findings(findings, "query")
    assert res == "Consolidated answer"

def test_chunking(manager):
    text = "A" * 2000
    chunks = manager._chunk_text(text, chunk_size=1000, overlap=200)
    assert len(chunks) > 1
    assert len(chunks[0]) == 1000
