from playwright.sync_api import sync_playwright
import time

def test_chat_persistence():
    """
    [Quality Gate] Verify that chat messages persist after a page reload.
    """
    print("Launching Chromium...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        print("Navigating to app...")
        page.goto("http://localhost:8002/")
        
        # 1. Send a unique message
        test_message = f"Persistence Check {int(time.time())}"
        print(f"Sending message: {test_message}")
        
        page.fill("#user-input", test_message)
        page.click("#send-btn")
        
        # Wait for appearance in chat (client-side append)
        page.wait_for_selector(f"text={test_message}", timeout=5000)
        print("Message appeared locally.")
        
        # 2. Reload the page
        print("Reloading page...")
        page.reload()
        page.wait_for_timeout(2000) # Wait for init
        
        # 3. Check for the message again
        visible = page.is_visible(f"text={test_message}")
        
        if visible:
            print("PASS: Message persisted after reload.")
        else:
            print("FAIL: Message NOT found after reload.")
            
        browser.close()

if __name__ == "__main__":
    test_chat_persistence()
