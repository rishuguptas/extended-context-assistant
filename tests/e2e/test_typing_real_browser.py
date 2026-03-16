from playwright.sync_api import sync_playwright
import time

def test_typing_real_browser():
    """
    [Quality Gate] Real browser test to verify typing.
    """
    print("Launching Chromium...")
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        print("Navigating to app...")
        page.goto("http://localhost:8002/")
        
        # Wait for hydration
        page.wait_for_timeout(1000)
        
        print("Checking input field...")
        input_field = page.locator("#user-input")
        
        # Check computed styles (debugging user's issue)
        styles = input_field.evaluate("""element => {
            const computed = window.getComputedStyle(element);
            return {
                pointerEvents: computed.pointerEvents,
                userSelect: computed.userSelect,
                zIndex: computed.zIndex,
                display: computed.display
            }
        }""")
        print(f"Computed Styles: {styles}")
        
        if styles['pointerEvents'] == 'none':
            print("FAIL: pointer-events is 'none'")
            browser.close()
            return
            
        # Attempt to type
        print("Attempting to type 'Hello World'...")
        try:
            input_field.click(timeout=2000)
            input_field.fill("Hello World")
            
            val = input_field.input_value()
            if val == "Hello World":
                print("PASS: Typing successful! Value matches.")
            else:
                print(f"FAIL: Value mismatch. Got '{val}'")
                
        except Exception as e:
            print(f"FAIL: Typing interaction failed: {e}")
            
            # Check for overlays
            print("Checking for overlays...")
            overlays = page.evaluate("""() => {
                const input = document.getElementById('user-input');
                const rect = input.getBoundingClientRect();
                const x = rect.left + rect.width / 2;
                const y = rect.top + rect.height / 2;
                const topElement = document.elementFromPoint(x, y);
                return {
                    id: topElement.id,
                    className: topElement.className,
                    tagName: topElement.tagName
                }
            }""")
            print(f"Top element at input center: {overlays}")

        browser.close()

if __name__ == "__main__":
    test_typing_real_browser()
