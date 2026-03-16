import pytest
from agents.citation_manager import CitationManager

def test_citation_manager_registration():
    manager = CitationManager()
    url1 = "https://example.com/1"
    url2 = "https://example.com/2"
    
    idx1 = manager.register_url(url1)
    idx2 = manager.register_url(url2)
    idx1_again = manager.register_url(url1)
    
    assert idx1 == 1
    assert idx2 == 2
    assert idx1_again == 1

def test_source_map_rendering():
    manager = CitationManager()
    manager.register_url("https://a.com")
    manager.register_url("https://b.com")
    
    source_map = manager.get_source_map()
    assert "[1] https://a.com" in source_map
    assert "[2] https://b.com" in source_map

def test_references_rendering():
    manager = CitationManager()
    manager.register_url("https://nvidia.com/news")
    
    refs = manager.render_references()
    assert "### Sources" in refs
    assert "1. [nvidia.com](https://nvidia.com/news)" in refs
