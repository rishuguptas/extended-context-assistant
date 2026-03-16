import requests
import uuid
import time
import sys

def verify_backend_persistence():
    base_url = "http://localhost:8002"
    thread_id = f"test_persist_{uuid.uuid4()}"
    test_message = f"Persistence Check {int(time.time())}"
    
    print(f"1. Sending message to thread '{thread_id}': {test_message}")
    chat_payload = {"message": test_message, "thread_id": thread_id}
    try:
        res = requests.post(f"{base_url}/chat", json=chat_payload)
        res.raise_for_status()
        print("   Message sent successfully.")
    except Exception as e:
        print(f"FAIL: Could not send message: {e}")
        sys.exit(1)
        
    print("2. Fetching state (simulating reload)...")
    try:
        res = requests.get(f"{base_url}/state?thread_id={thread_id}")
        res.raise_for_status()
        data = res.json()
        
        conversation = data.get("planes", {}).get("conversation", [])
        
        print(f"   Retrieved {len(conversation)} conversation entries.")
        
        found = False
        for entry in conversation:
            if test_message in entry.get("content", ""):
                found = True
                break
                
        if found:
            print("PASS: Message found in backend state.")
        else:
            print("FAIL: Message NOT found in backend state.")
            print(f"   Dump: {conversation}")
            sys.exit(1)
            
    except Exception as e:
        print(f"FAIL: Could not fetch state: {e}")
        sys.exit(1)

if __name__ == "__main__":
    verify_backend_persistence()
