import sys
import unittest
from tools.search_provider import SearchManager, MockSearchProvider

class TestSearchReliability(unittest.TestCase):
    def test_provider_rotation(self):
        print("\n🧪 Verification Script: Story 3.1 Search Reliability")
        
        # 1. Setup Manager with Primary (100% fail) and Backup (0% fail)
        primary = MockSearchProvider("Primary(Flaky)", fail_rate=1.0)
        backup = MockSearchProvider("Backup(Reliable)", fail_rate=0.0)
        
        manager = SearchManager([primary, backup])
        
        # 2. Execute Search
        print("Executing search for 'python tutorials'...")
        try:
            result = manager.execute("python tutorials")
            print(f"Result: {result}")
            
            # 3. Verify Result comes from Backup
            if "[Backup(Reliable)]" in result:
                print("✅ SUCCESS: Automatically rotated to Backup provider.")
            else:
                print(f"❌ FAILURE: Result came from unexpected provider: {result}")
                sys.exit(1)
                
        except Exception as e:
            print(f"❌ FAILURE: Search failed completely. Error: {e}")
            sys.exit(1)

if __name__ == "__main__":
    unittest.main()
