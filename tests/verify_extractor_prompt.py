import asyncio
from memory.semantic_extractor import SemanticExtractor
from memory.schemas import IntentType

# Mock LLM Client to return what we expect from Ollama
class MockOllamaClient:
    async def chat(self, messages, format=None):
        # We simulate the LLM's response
        # In a real test we'd hit the API, but here we want to verify the logic around the response parsing or if the prompt is valid.
        # Actually, let's try to run against the REAL SemanticExtractor if possible (it uses OllamaClient).
        # If I can't run real Ollama, I can't prove it's the LLM. 
        # But I can check if the system prompt was updated correctly.
        pass

async def test_extractor_prompt():
    extractor = SemanticExtractor()
    print("Checking System Prompt for META definition...")
    if "META =" in extractor.system_prompt and "Conversational control" in extractor.system_prompt:
        print("SUCCESS: System prompt contains META definition.")
    else:
        print("FAILURE: System prompt missing META definition.")
        print(extractor.system_prompt)

if __name__ == "__main__":
    asyncio.run(test_extractor_prompt())
