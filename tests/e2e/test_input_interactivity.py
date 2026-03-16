import requests
import sys

def test_input_interactivity_code_presence():
    """
    [Quality Gate] Verify that the served app.js contains the critical CSS overrides
    that fix the "I can't type" regression.
    """
    url = "http://localhost:8002/static/app.js"
    print(f"Fetching {url}...")
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        content = response.text
        
        # Check for the specific fix lines (Updated)
        checks = [
            # Removed webkitUserModify check as it was the cause of the bug
            "document.body.style.userSelect = 'auto';",
            # In CSS file, we should have checked for strict input styling, but here checking app.js logic
        ]
        
        missing = [check for check in checks if check not in content]
        
        if missing:
            print("FAIL: Critical regression fix lines are MISSING from served code:")
            for m in missing:
                print(f"  - {m}")
            sys.exit(1)
            
        print("PASS: Regression fix verified in served application code.")
        
    except Exception as e:
        print(f"FAIL: Could not verify code presence: {e}")
        sys.exit(1)

if __name__ == "__main__":
    test_input_interactivity_code_presence()
