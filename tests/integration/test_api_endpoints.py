"""
Integration Tests: FastAPI Endpoints
Test Architect: Murat (TEA)

Tests the FastAPI backend endpoints for thread management and chat functionality.

Coverage:
- /state endpoint (thread state retrieval)
- /chat endpoint (message processing)
- /threads endpoint (thread discovery)
- Thread isolation and persistence
"""

import pytest
from fastapi.testclient import TestClient


@pytest.mark.integration
@pytest.mark.api
class TestAPIEndpoints:
    """Integration tests for FastAPI endpoints."""
    
    def test_state_endpoint_returns_empty_state_for_new_thread(self, test_client):
        """
        Test /state endpoint returns empty planes for new thread.
        
        Given: New thread_id
        When: GET /state?thread_id=new_thread
        Then: Returns 200 with empty planes
        """
        response = test_client.get("/state", params={"thread_id": "new_thread_test"})
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure
        assert "planes" in data
        assert "conversation" in data["planes"]
        assert "rule" in data["planes"]
        assert "belief" in data["planes"]
        assert "execution" in data["planes"]
        
        # New thread should have empty planes
        assert len(data["planes"]["conversation"]) == 0
        assert len(data["planes"]["rule"]) == 0
    
    def test_chat_endpoint_processes_message(self, test_client):
        """
        Test /chat endpoint processes user message and returns response.
        
        Given: User message
        When: POST /chat with message
        Then: Returns 200 with agent response
        """
        payload = {
            "thread_id": "chat_test_thread",
            "message": "What is 2+2?",
            "intent": "GENERAL"
        }
        
        response = test_client.post("/chat", json=payload)
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify response structure
        assert "response" in data
        assert isinstance(data["response"], str)
        assert len(data["response"]) > 0
    
    def test_threads_endpoint_discovers_existing_threads(self, test_client):
        """
        Test /threads endpoint returns list of thread IDs.
        
        Given: Existing threads in storage
        When: GET /threads
        Then: Returns list of thread objects with id and name
        """
        # Create a thread first by sending a message
        test_client.post("/chat", json={
            "thread_id": "discovery_test",
            "message": "Test message",
            "intent": "GENERAL"
        })
        
        # Now discover threads
        response = test_client.get("/threads")
        
        assert response.status_code == 200
        data = response.json()
        
        # Verify structure -- response is a list directly
        assert isinstance(data, list)
        
        # Should find our test thread
        thread_ids = [t["id"] for t in data]
        assert "discovery_test" in thread_ids
    
    def test_thread_isolation(self, test_client):
        """
        Test that different threads maintain isolated memory.
        
        Given: Two different thread IDs
        When: Send budget rules to each thread
        Then: Each thread stores only its own rule
        """
        # Thread 1: Budget $5000
        test_client.post("/chat", json={
            "thread_id": "thread_isolation_1",
            "message": "My budget is $5000",
            "intent": "STORAGE"
        })
        
        # Thread 2: Budget $10000
        test_client.post("/chat", json={
            "thread_id": "thread_isolation_2",
            "message": "My budget is $10000",
            "intent": "STORAGE"
        })
        
        # Verify thread 1 state
        response1 = test_client.get("/state", params={"thread_id": "thread_isolation_1"})
        state1 = response1.json()
        
        # Verify thread 2 state
        response2 = test_client.get("/state", params={"thread_id": "thread_isolation_2"})
        state2 = response2.json()
        
        # Each thread should have exactly one budget rule
        assert len(state1["planes"]["rule"]) >= 1
        assert len(state2["planes"]["rule"]) >= 1
        
        # Rules should be different
        budget1 = [r for r in state1["planes"]["rule"] if "budget" in r["content"].lower()]
        budget2 = [r for r in state2["planes"]["rule"] if "budget" in r["content"].lower()]
        
        assert len(budget1) > 0
        assert len(budget2) > 0
        assert budget1[0]["content"] != budget2[0]["content"]


@pytest.mark.integration
@pytest.mark.api
@pytest.mark.slow
class TestChatSemanticIntegration:
    """Test integration between chat endpoint and semantic extraction."""
    
    def test_chat_extracts_and_stores_rules(self, test_client):
        """
        Test that /chat endpoint triggers semantic extraction and storage.
        
        Given: User message with budget constraint
        When: POST /chat with STORAGE intent
        Then: Rule stored in memory and returned in state
        """
        thread_id = "semantic_integration_test"
        
        # Send message with budget constraint
        chat_response = test_client.post("/chat", json={
            "thread_id": thread_id,
            "message": "My budget for this project is $10,000",
            "intent": "STORAGE"
        })
        
        assert chat_response.status_code == 200
        
        # Retrieve state
        state_response = test_client.get("/state", params={"thread_id": thread_id})
        state = state_response.json()
        
        # Verify rule was stored
        assert "planes" in state, "State response missing 'planes' key"
        assert "rule" in state["planes"], "Planes missing 'rule' key"
        
        budget_rules = [r for r in state["planes"]["rule"] if "budget" in r["content"].lower() or "10" in r["content"]]
        assert len(budget_rules) > 0, f"Expected budget rule, got rules: {state['planes']['rule']}"
    
    def test_chat_handles_compound_rules(self, test_client):
        """
        Test that /chat correctly processes compound rules via parser.
        
        Given: Message with compound rule ("X and Y")
        When: POST /chat
        Then: Both rules stored separately
        """
        thread_id = "compound_rule_test"
        
        chat_response = test_client.post("/chat", json={
            "thread_id": thread_id,
            "message": "My budget is $5000 and I prefer Python for the project",
            "intent": "STORAGE"
        })
        
        assert chat_response.status_code == 200
        
        # Retrieve state
        state_response = test_client.get("/state", params={"thread_id": thread_id})
        state = state_response.json()
        
        # Should have at least 2 rules (budget + language/preference)
        assert len(state["planes"]["rule"]) >= 2, f"Expected 2+ rules, got {len(state['planes']['rule'])}"
