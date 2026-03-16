import requests
import json
import time
import sys

BASE_URL = "http://127.0.0.1:8002"

def verify():
    print("🧪 Verification Script: Story 6.4 Ledger Deconfliction")
    
    # 1. Clear any existing state (by using a unique thread_id)
    thread_id = f"test_deconflict_{int(time.time())}"
    print(f"Using thread_id: {thread_id}")

    # 2. Set Initial Budget
    print("\n[Step 1] Sending: 'My budget is 5000'")
    resp = requests.post(f"{BASE_URL}/chat", json={"message": "My budget is 5000", "thread_id": thread_id})
    if resp.status_code != 200:
        print(f"❌ Failed to send message 1: {resp.text}")
        sys.exit(1)
        
    time.sleep(1) # Wait for processing
    
    # 3. Verify State 1
    resp = requests.get(f"{BASE_URL}/state", params={"thread_id": thread_id})
    state = resp.json()
    rules = state["planes"]["rule"]
    print(f"Rules after Step 1: {[r['content'] for r in rules]}")
    
    if not any("5000" in r['content'] for r in rules):
        print("❌ Initial budget not set!")
        sys.exit(1)

    # 4. Update Budget
    print("\n[Step 2] Sending: 'Actually, my budget is now 10000'")
    resp = requests.post(f"{BASE_URL}/chat", json={"message": "Actually, my budget is now 10000", "thread_id": thread_id})
    
    time.sleep(1) # Wait for processing

    # 5. Verify Deconfliction
    resp = requests.get(f"{BASE_URL}/state", params={"thread_id": thread_id})
    state = resp.json()
    rules = state["planes"]["rule"]
    rule_contents = [r['content'] for r in rules]
    print(f"Rules after Step 2: {rule_contents}")
    
    has_10k = any("10000" in r for r in rule_contents)
    has_5k = any("5000" in r for r in rule_contents)
    
    if has_10k and not has_5k:
        print("\n✅ SUCCESS: Deconfliction verified! 10000 key replaced 5000 key.")
    elif has_10k and has_5k:
        print("\n❌ FAILURE: Duplicate entries found (5000 was not removed).")
        sys.exit(1)
    else:
        print("\n❌ FAILURE: Unexpected state.")
        sys.exit(1)

if __name__ == "__main__":
    try:
        verify()
    except Exception as e:
        print(f"\n❌ Script Error: {e}")
        sys.exit(1)
