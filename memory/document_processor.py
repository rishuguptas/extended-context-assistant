import os
import json
from typing import List, Dict, Any
from .schemas import BeliefEntry

class DocumentProcessor:
    def __init__(self, chunk_size: int = 500):
        self.chunk_size = chunk_size

    def process_file(self, file_path: str) -> List[BeliefEntry]:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"File not found: {file_path}")
            
        ext = os.path.splitext(file_path)[1].lower()
        if ext == ".md":
            return self._process_markdown(file_path)
        elif ext == ".json":
            return self._process_json(file_path)
        else:
            # Fallback to plain text
            return self._process_text(file_path)

    def _process_markdown(self, file_path: str) -> List[BeliefEntry]:
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Simple paragraph-based chunking for POC
        paragraphs = content.split("\n\n")
        entries = []
        for i, p in enumerate(paragraphs):
            if p.strip():
                entries.append(BeliefEntry(
                    content=p.strip(),
                    metadata={
                        "source": file_path,
                        "chunk_id": i,
                        "type": "DocumentIndex"
                    }
                ))
        return entries

    def _process_json(self, file_path: str) -> List[BeliefEntry]:
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        entries = []
        # If it's a dict, convert keys to context
        if isinstance(data, dict):
            for k, v in data.items():
                entries.append(BeliefEntry(
                    content=f"{k}: {json.dumps(v)}",
                    metadata={
                        "source": file_path,
                        "key": k,
                        "type": "DocumentIndex"
                    }
                ))
        elif isinstance(data, list):
            for i, item in enumerate(data):
                entries.append(BeliefEntry(
                    content=json.dumps(item),
                    metadata={
                        "source": file_path,
                        "index": i,
                        "type": "DocumentIndex"
                    }
                ))
        return entries

    def _process_text(self, file_path: str) -> List[BeliefEntry]:
        with open(file_path, 'r') as f:
            content = f.read()
        
        # Fixed size chunking
        entries = []
        for i in range(0, len(content), self.chunk_size):
            chunk = content[i:i + self.chunk_size]
            entries.append(BeliefEntry(
                content=chunk,
                metadata={
                    "source": file_path,
                    "chunk_id": i // self.chunk_size,
                    "type": "DocumentIndex"
                }
            ))
        return entries
