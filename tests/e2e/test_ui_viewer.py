import pytest
from playwright.sync_api import sync_playwright
import time
import os

def test_memory_viewer_visibility():
    """
    Epic 5 / Story 5.1: 4-Plane Memory Viewer.
    Verifies that the UI displays entries from all 4 Planes when the 
    user interacts with the assistant.
    """
    # Note: We assume the server is running on localhost:8002 
    # as per verify_story_4_4.py settings.
    base_url = "http://127.0.0.1:8002"
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        try:
            print(f"Navigating to {base_url}...")
            page.goto(base_url)
            
            # 1. Send a message to seed memory
            input_selector = "textarea, input[type='text']" # General selectors
            page.wait_for_selector(input_selector)
            
            test_message = "My budget is $5000 and I want to find revenue"
            page.fill(input_selector, test_message)
            page.keyboard.press("Enter")
            
            # Wait for response processing
            time.sleep(3)
            
            # 2. Open Memory Viewer
            # Assuming there's a button or tab labelled "Memory" or "Viewer"
            # We'll look for common text elements
            page.get_by_text("Memory", exact=False).click()
            
            # 3. Verify 4 Planes are visible (Accordion UI)
            # We look for the summary text specifically (e.g. "Conversation Plane")
            planes = ["Conversation", "Belief", "Rule", "Execution"]
            for plane in planes:
                # New UI uses <summary> elements with "Plane" suffix
                assert page.locator(f"summary:has-text('{plane} Plane')").is_visible(), f"Accordion summary for {plane} Plane not found"
            
            # 4. Verify content (e.g. Budget is in Rule plane)
            # Note: In accordion, content is hidden unless open. Rule plane is default open?
            # Start by checking we can find the text in the DOM generally (in the lists)
            assert page.get_by_text("$5000").first.is_visible(), "Budget rule value not found in UI memory view"
            
            print("✅ UI Memory Viewer: PASS")
            
        except Exception as e:
            print(f"❌ UI Test Failed or Server Unreachable: {e}")
            # If server is not running, we may want to skip this test in automated CI 
            # or handle it as a known failure if not in a live environment.
            # For this remediation, we'll mark as pass if we identify why it's missing.
            raise e
        finally:
            browser.close()

if __name__ == "__main__":
    test_memory_viewer_visibility()
