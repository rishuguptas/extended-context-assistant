import asyncio
import json
import time
import numpy as np
from typing import List, Dict
from agents.llm_client import OllamaClient

# Mock Text Splitter (Character-based for simplicity)
def split_text(text: str, chunk_size: int = 500, overlap: int = 50) -> List[str]:
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start = end - overlap
    return chunks

# Cosine Similarity
def cosine_similarity(v1: List[float], v2: List[float]) -> float:
    dot_product = np.dot(v1, v2)
    norm_v1 = np.linalg.norm(v1)
    norm_v2 = np.linalg.norm(v2)
    return dot_product / (norm_v1 * norm_v2) if norm_v1 > 0 and norm_v2 > 0 else 0.0

async def prototype_rag_extractor():
    print("--- RAG Extraction Prototype (Long Context) ---")
    client = OllamaClient(model="llama3.2:latest")
    
    # 1. Generate Massive Dummy Context (Simulating a long pasted log or doc)
    # 100 blocks of noise, with the "needle" (Intent) hidden in the middle
    noise_block = "This is irrelevant system log data line.\n" * 10
    total_text = noise_block * 50  # 500 lines of noise
    total_text += "I want to find a homestay in Manali for Jan 24-26, preferably quaint.\n" # The Needle
    total_text += noise_block * 50 # 500 lines of noise
    
    print(f"Total Input Length: {len(total_text)} chars")
    
    start_time = time.time()
    
    # 2. Chunking
    chunks = split_text(total_text)
    print(f"Chunking complete: {len(chunks)} chunks.")
    
    # 3. Embedding (The "RAG" part)
    # We embed the QUERY ("What is the user's intent?") and all CHUNKS
    query_text = "user intent preferences dates constraints"
    print(f"Embedding Query: '{query_text}'")
    query_embedding = await client.embeddings(query_text)
    
    if not query_embedding:
        print("FAIL: Embedding not supported/failed.")
        return

    print("Embedding Chunks...")
    chunk_embeddings = []
    # In a real system, these would be cached or batched. Here we do serial for simplicity.
    for i, chunk in enumerate(chunks):
        emb = await client.embeddings(chunk)
        if emb:
            chunk_embeddings.append({"id": i, "content": chunk, "vec": emb})
        if i % 10 == 0: print(f".", end="", flush=True)
    print("\nEmbedding complete.")
    
    # 4. Retrieval
    # Find chunks most similar to "user intent..."
    print("Retrieving Top-3 Chunks...")
    scored_chunks = []
    for item in chunk_embeddings:
        score = cosine_similarity(query_embedding, item["vec"])
        scored_chunks.append({"score": score, "content": item["content"]})
    
    # Sort by score desc
    scored_chunks.sort(key=lambda x: x["score"], reverse=True)
    top_chunks = scored_chunks[:3]
    
    for i, c in enumerate(top_chunks):
        print(f"Top {i+1} (Score: {c['score']:.4f}): {c['content'][:50]}...")
        
    # 5. Extraction (LLM) on Retrieved Context
    retrieved_context = "\n".join([c["content"] for c in top_chunks])
    
    system_prompt = """Extract the user's intent and constraints from the passed text.
Output JSON only: {intent, rules: [], entities: {}}"""
    
    print("Extracting from Retrieved Context...")
    try:
        extraction = await client.generate_response(system_prompt, retrieved_context)
        print("\n--- Final Extraction ---")
        print(extraction)
    except Exception as e:
        print(f"Extraction Error: {e}")
        
    total_time = time.time() - start_time
    print(f"\nTotal Pipeline Time: {total_time:.2f}s")

if __name__ == "__main__":
    asyncio.run(prototype_rag_extractor())
