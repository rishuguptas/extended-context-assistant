
import requests
import time

BASE_URL = "http://localhost:8002"

def test_persistence():
    print("Testing Thread Lifecycle & Persistence...")
    
    # 1. Create Thread
    thread_id = f"test_thread_{int(time.time())}"
    res = requests.post(f"{BASE_URL}/threads", json={"id": thread_id, "name": "InitialName"})
    assert res.status_code == 200, f"Create failed: {res.text}"
    print(f"Created thread: {thread_id}")

    # 2. Verify in List
    res = requests.get(f"{BASE_URL}/threads")
    threads = res.json()
    assert any(t['id'] == thread_id and t['name'] == "InitialName" for t in threads), "Thread not found in list or name mismatch"
    print("Verified thread in list.")

    # 3. Rename Thread
    res = requests.post(f"{BASE_URL}/threads/{thread_id}/rename", json={"name": "RenamedName"})
    assert res.status_code == 200, f"Rename failed: {res.text}"
    
    # Verify Rename Persistence
    res = requests.get(f"{BASE_URL}/threads")
    threads = res.json()
    assert any(t['id'] == thread_id and t['name'] == "RenamedName" for t in threads), "Rename did not persist"
    print("Verified rename persistence.")

    # 4. Add Entry (requires /chat or manual injection if we had a POST /entry)
    # We can use /chat to create a rule
    print("Sending chat message to create rule...")
    res = requests.post(f"{BASE_URL}/chat", json={"message": "Memory: MyTestRule", "thread_id": thread_id})
    assert res.status_code == 200
    
    time.sleep(2) # Wait for agent
    
    # Get State
    res = requests.get(f"{BASE_URL}/state", params={"thread_id": thread_id})
    state = res.json()
    rules = state['planes']['rule']
    assert len(rules) > 0, "No rule created"
    rule_id = rules[0]['id']
    print(f"Created rule with ID: {rule_id}")

    # 5. Delete Entry
    res = requests.delete(f"{BASE_URL}/entry/rule/{rule_id}", params={"thread_id": thread_id})
    assert res.status_code == 200, f"Delete entry failed: {res.text}"
    
    # Verify Deletion Persistence
    res = requests.get(f"{BASE_URL}/state", params={"thread_id": thread_id})
    state = res.json()
    rules = state['planes']['rule']
    assert all(r['id'] != rule_id for r in rules), "Rule still exists after deletion"
    print("Verified entry deletion persistence.")

    # 6. Delete Thread
    res = requests.delete(f"{BASE_URL}/threads/{thread_id}")
    assert res.status_code == 200, f"Delete thread failed: {res.text}"
    
    # Verify Thread Deletion Persistence
    res = requests.get(f"{BASE_URL}/threads")
    threads = res.json()
    assert all(t['id'] != thread_id for t in threads), "Thread still exists after deletion"
    print("Verified thread deletion persistence.")

    print("\nALL PERSISTENCE TESTS PASSED!")

if __name__ == "__main__":
    try:
        test_persistence()
    except Exception as e:
        print(f"TEST FAILED: {e}")
