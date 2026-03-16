import pytest
import os
import json
from datetime import datetime
from memory.archive_searcher import ArchiveSearcher
from memory.schemas import PlaneType

@pytest.fixture
def search_env(test_storage_dir):
    """Setup a directory with a conversation.json file for searching."""
    session_id = "test_session"
    thread_id = "test_thread"
    thread_path = test_storage_dir / session_id / thread_id
    thread_path.mkdir(parents=True, exist_ok=True)
    
    conv_file = thread_path / f"{PlaneType.CONVERSATION.value}.json"
    
    # Mock conversation data
    data = {
        "version": "1.0",
        "entries": [
            {
                "id": "1",
                "role": "user",
                "content": "Why are jewellers offering 0 making charges on diamonds?",
                "timestamp": datetime.now().isoformat()
            },
            {
                "id": "2",
                "role": "assistant",
                "content": "It is usually a marketing tactic to attract more customers during festive seasons.",
                "timestamp": datetime.now().isoformat()
            },
            {
                "id": "3",
                "role": "user",
                "content": "What about gold prices in Mumbai?",
                "timestamp": datetime.now().isoformat()
            }
        ]
    }
    
    with open(conv_file, "w") as f:
        json.dump(data, f)
        
    return {
        "root": str(test_storage_dir),
        "session": session_id,
        "thread": thread_id
    }

def test_archive_search_hit(search_env):
    searcher = ArchiveSearcher(
        storage_root=search_env["root"],
        session_id=search_env["session"],
        thread_id=search_env["thread"]
    )
    
    # Exact match word overlap
    results = searcher.search("jewellers charges")
    assert len(results) >= 1
    assert "jewellers" in str(results[0]["content"]).lower()
    
    # Partial match
    results = searcher.search("Mumbai prices")
    assert len(results) >= 1
    assert "Mumbai" in str(results[0]["content"])

def test_archive_search_miss(search_env):
    searcher = ArchiveSearcher(
        storage_root=search_env["root"],
        session_id=search_env["session"],
        thread_id=search_env["thread"]
    )
    
    # No match
    results = searcher.search("Platypus Xylophone")
    assert len(results) == 0

def test_archive_search_no_file(test_storage_dir):
    searcher = ArchiveSearcher(
        storage_root=str(test_storage_dir),
        session_id="empty",
        thread_id="none"
    )
    results = searcher.search("testing")
    assert results == []

def test_archive_search_invalid_query(search_env):
    searcher = ArchiveSearcher(
        storage_root=search_env["root"],
        session_id=search_env["session"],
        thread_id=search_env["thread"]
    )
    # Query is not a string
    results = searcher.search(None)
    assert results == []
    results = searcher.search({"not": "a string"})
    assert results == []
