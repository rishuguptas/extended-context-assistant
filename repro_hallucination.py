import asyncio
from agents.llm_client import OllamaClient

async def repro():
    client = OllamaClient()
    
    context = """
    Search Results:
    1. Joyalukkas: Pay zero making charges on Gold... get up to 50% off on Diamonds.
    2. GIVA: Diamond Jewellery 100% Off On Making.
    3. Regal Jewellers: Zero Making Charges on Gold.
    4. Reddit: How can they give 0% making charge on gold? (Discussion on Dubai gold souq having 0% charges).
    """
    
    query = "why are jewellers offering 0 making charges on diamond jewellery but not so much on gold alone?"
    
    prompt = f"""
    You are a helpful assistant. Answer the user's question using ONLY the context provided.
    
    Context:
    {context}
    
    User Question: {query}
    """
    
    print("--- PROMPT ---")
    print(prompt)
    print("--- RESPONSE ---")
    
    # Use generate_response or chat directly since stream_chat doesn't exist on OllamaClient
    try:
        response = await client.generate_response(system_prompt="You are a helpful assistant.", user_prompt=prompt)
        print(response)
    except Exception as e:
        print(f"Error: {e}")
        
    print("\n--- END ---")

if __name__ == "__main__":
    asyncio.run(repro())
