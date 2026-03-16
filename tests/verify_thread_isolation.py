import asyncio
import httpx
import time

async def send_chat(client, thread_id, message):
    print(f"[{thread_id}] Sending: {message}")
    response = await client.post("http://localhost:8002/chat", json={
        "message": message,
        "thread_id": thread_id
    })
    return response.json()

async def get_state(client, thread_id):
    response = await client.get(f"http://localhost:8002/state?thread_id={thread_id}")
    return response.json()

async def verify_isolation():
    async with httpx.AsyncClient(timeout=30.0) as client:
        # 1. Setup Thread A (Python)
        print("Seting up Thread A...")
        await send_chat(client, "thread_python", "I am working on a Python project.")
        
        # 2. Setup Thread B (Manali)
        print("Seting up Thread B...")
        await send_chat(client, "thread_manali", "I want to visit Manali.")
        
        # 3. Verify Initial Isolation
        print("Verifying Initial Isolation...")
        state_python = await get_state(client, "thread_python")
        state_manali = await get_state(client, "thread_manali")
        
        p_content = str(state_python['planes']['conversation'])
        m_content = str(state_manali['planes']['conversation'])
        
        assert "Python" in p_content and "Manali" not in p_content
        assert "Manali" in m_content and "Python" not in m_content
        print("SUCCESS: Initial isolation verified.")

        # 4. Stress Test: Concurrent Requests
        print("Firing Concurrent Requests...")
        tasks = [
            send_chat(client, "thread_python", "What language am I using?"),
            send_chat(client, "thread_manali", "Where am I going?")
        ]
        results = await asyncio.gather(*tasks)
        
        print(f"Python Response: {results[0]['response']}")
        print(f"Manali Response: {results[1]['response']}")
        
        assert "python" in results[0]['response'].lower()
        assert "manali" in results[1]['response'].lower()
        
        print("\n--- FINAL RESULTS ---")
        print("SUCCESS: Concurrency isolation enforced. No leakage detected.")

if __name__ == "__main__":
    try:
        asyncio.run(verify_isolation())
    except Exception as e:
        print(f"Isolation Test FAILED: {e}")
