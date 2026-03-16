"""
Pytest Configuration and Shared Fixtures
Test Architect: Murat (TEA)

This module provides shared fixtures for integration and unit tests.
"""

import pytest
import asyncio
import sys
import os
from pathlib import Path
from typing import AsyncGenerator
from fastapi.testclient import TestClient

# Add project root to path
sys.path.append(str(Path(__file__).parent.parent.absolute()))

# Import application components
from server import app
from memory.engine import MemoryEngine
from memory.semantic_extractor import SemanticExtractor
from agents.llm_client import OllamaClient





@pytest.fixture
def test_storage_dir(tmp_path: Path) -> Path:
    """Provide a temporary storage directory for tests."""
    storage = tmp_path / "_storage" / "test"
    storage.mkdir(parents=True, exist_ok=True)
    return storage


@pytest.fixture
def test_client() -> TestClient:
    """
    Provide a FastAPI test client.
    
    Usage:
        def test_endpoint(test_client):
            response = test_client.get("/state?thread_id=test")
            assert response.status_code == 200
    """
    return TestClient(app)


@pytest.fixture
async def llm_client() -> OllamaClient:
    """
    Provide an Ollama LLM client for semantic extraction tests.
    
    Usage:
        async def test_extraction(llm_client):
            result = await llm_client.generate("test prompt")
            assert result is not None
    """
    return OllamaClient(
        base_url="http://localhost:11434",
        model="llama3.2:latest"
    )


@pytest.fixture
async def semantic_extractor(llm_client: OllamaClient) -> SemanticExtractor:
    """
    Provide a SemanticExtractor instance for testing.
    
    Usage:
        async def test_rule_extraction(semantic_extractor):
            analysis = await semantic_extractor.analyze("My budget is $5000")
            assert "rules" in analysis
    """
    return SemanticExtractor(client=llm_client)


@pytest.fixture
def memory_engine(test_storage_dir: Path) -> MemoryEngine:
    """
    Provide a MemoryEngine instance with isolated storage.
    
    Usage:
        def test_memory_storage(memory_engine):
            memory_engine.process_turn("Test input")
            state = memory_engine.get_state()
            assert len(state["conversation"]) > 0
    """
    return MemoryEngine(
        thread_id="test_thread",
        storage_root=str(test_storage_dir)
    )


@pytest.fixture
def sample_queries():
    """
    Provide a collection of sample queries for testing semantic extraction.
    
    Returns dict with query categories and example inputs.
    """
    return {
        "budget_constraints": [
            "My budget is $5000",
            "I can spend up to 10000 rupees",
            "Looking for accommodation under 3000"
        ],
        "location_preferences": [
            "I want to visit Manali",
            "Find me hotels in Goa",
            "Planning a trip to Shimla"
        ],
        "compound_rules": [
            "My budget is $5000 and I'm learning Python",
            "Find accommodation in Manali for dates 24-26 January",
            "I prefer homestays over hotels and want something quaint"
        ],
        "multi_value": [
            "Family of 4 with kids aged 5 and 10",
            "Team size is 5 people",
            "Support languages: Python, JavaScript, and TypeScript"
        ],
        "anti_patterns": [
            '{"search": "hotels in Manali"}',
            "What is my budget?",
            "search for hotels under 5000"
        ]
    }


# Pytest hooks for custom reporting
def pytest_configure(config):
    """Configure pytest with custom settings."""
    config.addinivalue_line(
        "markers",
        "llm_required: Tests that require a running Ollama instance"
    )


def pytest_collection_modifyitems(config, items):
    """Modify test collection to add markers automatically."""
    for item in items:
        # Auto-mark tests in integration/ directory
        if "integration" in str(item.fspath):
            item.add_marker(pytest.mark.integration)
        
        # Auto-mark async tests as requiring event loop
        if asyncio.iscoroutinefunction(item.function):
            item.add_marker(pytest.mark.asyncio)
