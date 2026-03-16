import pytest
import os
import json
from memory.document_processor import DocumentProcessor
from memory.schemas import BeliefEntry

@pytest.fixture
def processor():
    return DocumentProcessor(chunk_size=100)

def test_process_file_not_found(processor):
    with pytest.raises(FileNotFoundError):
        processor.process_file("non_existent_file.txt")

def test_process_markdown(processor, tmp_path):
    md_file = tmp_path / "test.md"
    content = "Paragraph 1\n\nParagraph 2\n\nParagraph 3"
    md_file.write_text(content)
    
    entries = processor.process_file(str(md_file))
    
    assert len(entries) == 3
    assert entries[0].content == "Paragraph 1"
    assert entries[1].content == "Paragraph 2"
    assert entries[0].metadata["chunk_id"] == 0
    assert entries[0].metadata["source"] == str(md_file)

def test_process_json_dict(processor, tmp_path):
    json_file = tmp_path / "test.json"
    data = {"key1": "value1", "key2": "value2"}
    json_file.write_text(json.dumps(data))
    
    entries = processor.process_file(str(json_file))
    
    assert len(entries) == 2
    # One of them should be "key1: \"value1\""
    contents = [e.content for e in entries]
    assert "key1: \"value1\"" in contents
    assert entries[0].metadata["type"] == "DocumentIndex"

def test_process_json_list(processor, tmp_path):
    json_file = tmp_path / "test.json"
    data = ["item1", "item2", "item3"]
    json_file.write_text(json.dumps(data))
    
    entries = processor.process_file(str(json_file))
    
    assert len(entries) == 3
    assert entries[0].content == "\"item1\""
    assert entries[0].metadata["index"] == 0

def test_process_text_fallback(processor, tmp_path):
    txt_file = tmp_path / "test.txt"
    # Create content longer than chunk_size (100)
    content = "A" * 250
    txt_file.write_text(content)
    
    entries = processor.process_file(str(txt_file))
    
    # 250 / 100 = 2.5 -> 3 chunks
    assert len(entries) == 3
    assert entries[0].content == "A" * 100
    assert entries[2].content == "A" * 50
    assert entries[1].metadata["chunk_id"] == 1
