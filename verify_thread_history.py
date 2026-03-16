import requests
import time
import json

BASE_URL = "http://localhost:8002"

def verify_thread_history():
    print("=== VERIFYING THREAD HISTORY VISIBILITY ===\n")
    
    # 1. Create a new thread
    thread_id = f"history_test_{int(time.time())}"
    print(f"[1] Creating thread: {thread_id}")
    res = requests.post(f"{BASE_URL}/threads", json={"id": thread_id, "name": "History Test"})
    if res.status_code != 200:
        print(f"FAIL: Create thread failed: {res.text}")
        return

    # 2. Add a message to this thread
    message = "This is a visible test message."
    print(f"[2] Sending message: '{message}'")
    res = requests.post(f"{BASE_URL}/chat", json={"message": message, "thread_id": thread_id})
    if res.status_code != 200:
        print(f"FAIL: Chat failed: {res.text}")
        return
        
    # 3. Retrieve State for this thread
    print(f"[3] Fetching state for thread: {thread_id}")
    res = requests.get(f"{BASE_URL}/state", params={"thread_id": thread_id})
    if res.status_code != 200:
        print(f"FAIL: Get state failed: {res.text}")
        return
        
    data = res.json()
    conversation = data.get("planes", {}).get("conversation", [])
    
    print(f"    - Conversation entries found: {len(conversation)}")
    
    found = False
    for entry in conversation:
        # Check User Message
        if entry.get("role") == "user" and entry.get("content") == message:
            print("PASS: User message found in history.")
            found = True
        # Check Assistant Response
        if entry.get("role") == "assistant":
            print(f"PASS: Assistant response found: {entry.get('content')[:30]}...")

    if not found:
        print("FAIL: Conversation history looks empty or missing proper entries.")
        print(f"Debug Data: {json.dumps(conversation, indent=2)}")

    # 4. Cleanup
    requests.delete(f"{BASE_URL}/threads/{thread_id}")
    print("\n=== VERIFICATION COMPLETE ===")

if __name__ == "__main__":
    verify_thread_history()
