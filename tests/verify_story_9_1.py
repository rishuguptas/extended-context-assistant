import requests
import sys
import json

BASE_URL = "http://127.0.0.1:8002"

def verify():
    print("🧪 Verification Script: Story 9.1 System Control Panel")
    
    # 1. Get Initial Config
    print("\n[Step 1] Fetching default config...")
    resp = requests.get(f"{BASE_URL}/config")
    if resp.status_code != 200:
        print(f"❌ API Error: {resp.text}")
        sys.exit(1)
    
    config = resp.json()
    print(f"Default Config: {config}")
    
    if config.get("safety_gating") is not True:
        print("❌ 'safety_gating' should be True by default.")
        sys.exit(1)

    # 2. Update Config
    print("\n[Step 2] Toggling 'safety_gating' to False...")
    resp = requests.post(f"{BASE_URL}/config", json={"key": "safety_gating", "value": False})
    if resp.status_code != 200:
        print(f"❌ Update Failed: {resp.text}")
        sys.exit(1)
    
    updated_config = resp.json()["config"]
    if updated_config.get("safety_gating") is not False:
        print("❌ Update response did not reflect change.")
        sys.exit(1)

    # 3. Verify Persistence
    print("\n[Step 3] verifying persistence via GET...")
    resp = requests.get(f"{BASE_URL}/config")
    config_final = resp.json()
    
    if config_final.get("safety_gating") is False:
        print("✅ SUCCESS: Config updated and persisted.")
    else:
        print("❌ FAILURE: Persistence check failed.")
        sys.exit(1)

if __name__ == "__main__":
    verify()
