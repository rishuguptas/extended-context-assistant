from memory.engine import MemoryEngine
from memory.schemas import PlaneType
import os
import shutil

def test_cross_file_fact_correlation():
    # Setup isolated test directory
    test_storage = "_test_storage_correlation"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    # Create two mock files
    os.makedirs("test_data", exist_ok=True)
    with open("test_data/rules.json", "w") as f:
        f.write('{"budget": 5000, "currency": "USD"}')
    
    with open("test_data/expenses.md", "w") as f:
        f.write("Transaction: $3000 spent on cloud hosting.")
        
    engine = MemoryEngine(storage_root=test_storage, session_id="test_corr")
    
    # 1. Index both files
    engine.index_file("test_data/rules.json")
    engine.index_file("test_data/expenses.md")
    
    # 2. Verify: Both document types indexed
    snapshot = engine.get_planes_snapshot()
    beliefs = snapshot[PlaneType.BELIEF]
    assert any("budget: 5000" in b.content.lower() for b in beliefs)
    assert any("$3000 spent" in b.content.lower() for b in beliefs)
    
    # 3. Simulate Correlation Query
    # In a real model interaction, the LLM would see both in the prefix or call the tool
    # Here we verify the RLM retrieval finds both relevant chunks
    
    # Query for budget
    budget_result = engine.tools.execute_tool("query_belief_plane", {"query": "budget"})
    # Query for spending
    spending_result = engine.tools.execute_tool("query_belief_plane", {"query": "spent"})
    
    assert len(budget_result["results"]) >= 1
    assert len(spending_result["results"]) >= 1
    
    # Verify the values are correct for synthesis
    assert "5000" in budget_result["results"][0]["content"]
    assert "3000" in spending_result["results"][0]["content"]

    # CONCLUSION: The assistant has access to the disparate facts required for "correlative reasoning".

    # Cleanup
    shutil.rmtree(test_storage)
    shutil.rmtree("test_data")
