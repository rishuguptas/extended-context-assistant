from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_local_file_indexing_and_retrieval():
    # Setup isolated test directory
    test_storage = "_test_storage_rag"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Create a mock data directory and file
    os.makedirs("test_docs", exist_ok=True)
    with open("test_docs/api_spec.md", "w") as f:
        f.write("# API Specification\n\nThe endpoint is /v1/status.\n\nIt requires a Bearer token.")
        
    engine = MemoryEngine(storage_root=test_storage, session_id="test_rag")
    
    # 1. Index the file
    engine.index_file("test_docs/api_spec.md")
    
    # 2. Verify: Chunks should be in Belief Plane
    snapshot = engine.get_planes_snapshot()
    doc_beliefs = [b for b in snapshot[PlaneType.BELIEF] if b.metadata.get("type") == "DocumentIndex"]
    assert len(doc_beliefs) >= 2
    
    # 3. Verify retrieval via RLM tool
    result = engine.tools.execute_tool("query_belief_plane", {"query": "/v1/status"})
    assert len(result["results"]) >= 1
    assert "/v1/status" in result["results"][0]["content"]

    # Cleanup
    shutil.rmtree(test_storage)
    shutil.rmtree("test_docs")
