import asyncio
import json
from agents.llm_client import OllamaClient

async def prototype_semantic_extraction():
    print("--- Semantic Extraction Prototype (LLM-based) ---")
    
    # 1. Setup Client
    client = OllamaClient(model="llama3.2:latest") 
    
    # 2. Define the Target Schema (Simulating Pydantic/Instructor)
    schema = {
        "intent": "RETRIEVAL | STORAGE | EXECUTION | GENERAL",
        "rules": [
            {"type": "preference | constraint | fact", "content": "description of the rule"}
        ],
        "entities": {
            "location": "string or null", 
            "date_range": "string or null",
            "budget": "string or null"
        }
    }
    
    # 3. Construct System Prompt
    system_prompt = f"""You are a precise semantic extractor. 
Your goal is to parse the user's natural language query into a structured JSON object.
Capture EVERY preference, date, and constraint.

Target JSON Schema:
{json.dumps(schema, indent=2)}

Output ONLY valid JSON. No markdown, no explanations."""

    # 4. User Query
    user_query = "help me find an accomodation in my budget in Manali for the 24-26 January, I prefer homestays over hotels, preferably quaint"
    print(f"Query: {user_query}")
    
    # 5. Call LLM
    print("Sending to LLM...")
    try:
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_query}
        ]
        response = await client.chat(messages)
        content = response.get("message", {}).get("content", "")
        
        # 6. Parse & Display
        print("\n--- Raw Output ---")
        print(content)
        
        print("\n--- Parsed Structural Data ---")
        try:
            data = json.loads(content)
            print(f"Intent: {data.get('intent')}")
            print("Rules/Preferences:")
            for rule in data.get("rules", []):
                print(f" - [{rule.get('type')}] {rule.get('content')}")
            print("Entities:")
            print(json.dumps(data.get("entities"), indent=2))
        except json.JSONDecodeError:
            print("FAIL: LLM did not return valid JSON.")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(prototype_semantic_extraction())
