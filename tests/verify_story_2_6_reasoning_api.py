import asyncio
import os
import yaml
from agents.llm_client import ReasoningClient

async def main():
    print("🚀 Verifying Story 2.6: Unified Reasoning API (GitHub Models)")
    
    # Load config
    try:
        with open("config.yaml", "r") as f:
            config = yaml.safe_load(f)
    except Exception as e:
        print(f"❌ Failed to load config: {e}")
        return

    llm_cfg = config.get("llm", {})
    client = ReasoningClient(llm_cfg)
    
    print(f"📡 Provider: {llm_cfg.get('provider')}")
    print(f"🤖 Model: {llm_cfg.get('model')}")
    
    # Test 1: Simple Generation
    print("\n--- Test 1: Simple Generation ---")
    try:
        response = await client.generate_response(
            "You are a helpful assistant.",
            "Tell me a joke about AI."
        )
        print(f"✅ Response: {response[:100]}...")
    except Exception as e:
        print(f"❌ Generation failed: {e}")

    # Test 2: Tool Calling (Mock tool)
    print("\n--- Test 2: Tool Calling ---")
    tools = [
        {
            "type": "function",
            "function": {
                "name": "get_weather",
                "description": "Get weather for a city",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "city": {"type": "string"}
                    },
                    "required": ["city"]
                }
            }
        }
    ]
    
    messages = [
        {"role": "user", "content": "What is the weather in London?"}
    ]
    
    try:
        result = await client.chat(messages, tools=tools)
        message = result.get("message", {})
        print(f"✅ Result Message: {message}")
        
        if message.get("tool_calls"):
            print(f"🎯 Tool Call Detected: {message['tool_calls'][0]['function']['name']}")
        else:
            print("⚠️ No tool call detected (Model might have answered directly).")
            
    except Exception as e:
        print(f"❌ Tool calling failed: {e}")

    # Test 3: Embeddings Fallback
    print("\n--- Test 3: Embeddings Fallback ---")
    try:
        embedding = await client.embeddings("Test string for embeddings.")
        if len(embedding) > 0:
            print(f"✅ Embeddings received (length: {len(embedding)})")
        else:
            print("⚠️ Embeddings returned empty (Ollama might be down).")
    except Exception as e:
        print(f"❌ Embeddings failed: {e}")

if __name__ == "__main__":
    asyncio.run(main())
