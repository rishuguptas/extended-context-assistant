import requests
import json

def inspect_conversation_payload():
    # Use the known active thread ID
    thread_id = "thread_1768932364819"
    url = f"http://localhost:8002/state?thread_id={thread_id}"
    
    print(f"Fetching state for {thread_id}...")
    try:
        res = requests.get(url)
        if res.status_code != 200:
            print(f"Error: {res.status_code}")
            return
            
        data = res.json()
        conv_plane = data.get("planes", {}).get("conversation", [])
        
        print(f"Conversation Items: {len(conv_plane)}")
        if conv_plane:
            print("First Item Structure:")
            print(json.dumps(conv_plane[0], indent=2))
            
            # Check fields expected by app.js: role, content, metadata
            item = conv_plane[0]
            missing = []
            if "role" not in item: missing.append("role")
            if "content" not in item: missing.append("content")
            if "metadata" not in item: missing.append("metadata")
            
            if missing:
                print(f"CRITICAL: Missing fields expected by frontend: {missing}")
            else:
                print("Structure looks correct for frontend.")
        else:
            print("Conversation plane is empty in API response!")

    except Exception as e:
        print(f"Request failed: {e}")

if __name__ == "__main__":
    inspect_conversation_payload()
