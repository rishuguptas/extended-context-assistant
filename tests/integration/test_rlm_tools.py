from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_rlm_tool_functional_retrieval():
    # Setup isolated test directory
    test_storage = "_test_storage_tools"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    engine = MemoryEngine(storage_root=test_storage, session_id="test_tools")
    
    # Add a rule manually
    engine.process_turn("Rule: Budget is exactly $5000.")
    
    # Verify tool retrieval
    tool_defs = engine.tools.get_tool_definitions()
    assert any(t["function"]["name"] == "query_rule_plane" for t in tool_defs)
    
    # Execute the tool
    result = engine.tools.execute_tool("query_rule_plane", {"query": "budget"})
    
    assert len(result["results"]) >= 1
    assert "$5000" in result["results"][0]["content"]

    # Cleanup
    shutil.rmtree(test_storage)
