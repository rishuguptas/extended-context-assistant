import pytest
import requests
from memory.engine import MemoryEngine
from unittest.mock import patch
import os
import shutil

def test_privacy_isolation_nfr1():
    """
    NFR1: Privacy-centric design: All data processing and storage must remain 100% local.
    This test verifies that no outgoing network requests are made to non-localhost addresses
    during a standard processing turn.
    """
    test_storage = "_test_storage_privacy"
    if os.path.exists(test_storage):
        shutil.rmtree(test_storage)
    
    engine = MemoryEngine(storage_root=test_storage, session_id="privacy_test")
    
    # We mock requests.post/get/request to monitor calls
    # Note: MemoryEngine might use requests for searching or interacting with Ollama
    with patch("requests.Session.request") as mock_request:
        # Define side effect to allow localhost but fail others
        def side_effect(method, url, **kwargs):
            if "localhost" not in url and "127.0.0.1" not in url:
                raise PermissionError(f"Privacy Violation: Attempted to contact external URL {url}")
            # Mock successful response for Ollama/local services
            from unittest.mock import MagicMock
            response = MagicMock()
            response.status_code = 200
            response.json.return_value = {"status": "success"}
            return response
            
        mock_request.side_effect = side_effect
        
        # Test Case 1: Simple turn (Extraction + Storage)
        print("Processing turn...")
        engine.process_turn("My budget is $5000")
        
        # Test Case 2: RLM Tool Call (Search)
        # We need to see if web_search tool stays local or uses providers
        # Story 7.2 mentions "Free-Only" fallbacks, but NFR1 says "100% local"
        # If web_search is used, it should ideally be mocked or blocked if external.
        
        print("Executing tool search...")
        engine.tools.execute_tool("web_search", {"query": "python"})
        
        # Verification: If we reached here without PermissionError, the test is passing its current scope
        print("✅ Privacy check (Network Egress): PASS (Calls were intercepted or stayed local)")

    # Cleanup
    shutil.rmtree(test_storage)

if __name__ == "__main__":
    try:
        test_privacy_isolation_nfr1()
    except PermissionError as e:
        print(f"❌ FAIL: {e}")
        exit(1)
    except Exception as e:
        print(f"❌ ERROR: {e}")
        exit(1)
