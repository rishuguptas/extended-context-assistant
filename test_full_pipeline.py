import asyncio
import os
import yaml
from memory.engine import MemoryEngine
from tools.rlm_tools import RLMTools

async def test_search_extraction_inference():
    print("=== STARTING FULL PIPELINE VERIFICATION ===\n")
    
    # 0. Setup
    print("[0] Initializing Engine & Tools...")
    engine = MemoryEngine(session_id="pipeline_test", thread_id="main")
    
    # Force load config if not loaded
    if os.path.exists("config.yaml"):
        with open("config.yaml", "r") as f:
            cfg = yaml.safe_load(f)
            if cfg and "tavily" in cfg:
                engine.config["tavily_api_key"] = cfg["tavily"].get("api_key")
    
    tools = RLMTools(engine.rlm, engine.intelligence, engine=engine)
    print("    - Tools initialized.\n")

    # 1. Test Web Search
    query = "Manali homestay under 5000"
    print(f"[1] Testing Web Search (Query: '{query}')...")
    
    # We use execute_tool to test the full path including RLMTools logic
    search_result = await tools.execute_tool("web_search", {"query": query})
    
    if search_result.get("status") != "success":
        print(f"FAIL: Web search failed. Message: {search_result.get('message')}")
        return
        
    result_text = search_result.get("result", "")
    print(f"    - Search successful. Result length: {len(result_text)}")
    
    if "Manali" not in result_text and "homestay" not in result_text:
        print("FAIL: Search results irrelevant. Keywords missing.")
        print(f"DEBUG OUTPUT: {result_text[:200]}...")
        return
    
    # Extract a URL from the plain text result (simple parsing for test)
    # Format: 1. Title\nURL: https://...
    import re
    url_match = re.search(r"URL: (https?://[^\s]+)", result_text)
    if not url_match:
        print("FAIL: No URLs found in search results.")
        return
        
    test_url = url_match.group(1)
    print(f"PASS: Found URL to extract: {test_url}\n")

    # 2. Test Content Extraction
    print(f"[2] Testing Content Extraction (URL: {test_url})...")
    
    extract_result = await tools.execute_tool("extract_web_content", {"urls": [test_url], "query": "price amenities"})
    
    if extract_result.get("status") != "success":
        print(f"FAIL: Extraction failed. Message: {extract_result.get('message')}")
        return
        
    results_list = extract_result.get("results", [])
    if not results_list:
        print("FAIL: No results returned from extraction.")
        return
        
    first_res = results_list[0]
    if first_res.get("error"):
        print(f"FAIL: Extraction error for URL: {first_res.get('error')}")
        return
        
    # Check for distilled facts (Inference)
    distilled_facts = first_res.get("distilled_facts", [])
    print(f"    - Extraction successful. Metadata keys: {first_res.keys()}")
    
    if not distilled_facts:
        # If raw content is there but no facts, inference might be mocked or failed
        print("WARNING: No distilled facts found. Checking raw content...")
        if first_res.get("raw_content"):
             print(f"    - Raw content present ({len(first_res.get('raw_content'))} chars).")
        else:
             print("FAIL: Neither raw content nor distilled facts returned.")
             return
    else:
        print(f"PASS: Inference successful. {len(distilled_facts)} facts distilled.")
        print(f"      Sample Fact: {distilled_facts[0]}")

    print("\n=== PIPELINE VERIFICATION SUCCESSFUL ===")

if __name__ == "__main__":
    asyncio.run(test_search_extraction_inference())
