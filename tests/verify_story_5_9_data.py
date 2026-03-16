import requests
import sys

BASE_URL = "http://127.0.0.1:8002"

def verify():
    print("🧪 Verification Script: Story 5.9 Execution Log Data")
    
    # Send message with execution intent
    print("\nSending: 'Search for weather in Tokyo'")
    resp = requests.post(f"{BASE_URL}/chat", json={"message": "Search for weather in Tokyo", "thread_id": "test_drawer"})
    
    if resp.status_code != 200:
        print(f"❌ API Error: {resp.text}")
        sys.exit(1)
        
    data = resp.json()
    metadata = data.get("metadata", {})
    exec_log = metadata.get("execution_log")
    
    if exec_log and "INTENT IDENTIFIED: EXECUTION" in exec_log:
        print("\n✅ SUCCESS: Execution Log present in metadata.")
        print(f"Preview: {exec_log[:50]}...")
    else:
        print("\n❌ FAILURE: Execution Log missing or incorrect.")
        print(f"Metadata keys: {metadata.keys()}")
        sys.exit(1)

if __name__ == "__main__":
    verify()
