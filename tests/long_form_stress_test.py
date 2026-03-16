import asyncio
import json
import logging
from memory.engine import MemoryEngine
from memory.schemas import PlaneType

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def long_form_stress_test():
    # Initialize a fresh thread for the test
    engine = MemoryEngine(session_id="stress_test", thread_id="long_form_1")
    
    # Sequence of turns with evolving facts and noisy input
    conversation = [
        "Hi there! My name is Alice and I'm a senior frontend developer.",
        "I'm starting a new project in the E-commerce domain.",
        "My budget for this project is $10,000.",
        "I want to use React for the UI and Python for the backend.",
        "Wait, I actually decided to switch the backend to Node.js for better integration.",
        "Also, we should reduce the budget to $8,000. We need to be more efficient.",
        "I'm actually a full-stack developer, not just frontend.",
        "The project is now a Fintech app, E-commerce was too competitive.",
        "Let's use Next.js instead of plain React.",
        "Final check: What is my budget, my role, and my framework choice?"
    ]
    
    print("\n=== STARTING LONG-FORM STRESS TEST ===\n")
    
    for i, turn in enumerate(conversation):
        print(f"Turn {i+1}: {turn}")
        await engine.process_turn(turn)
        
        # Take a snapshot of the planes
        snapshot = engine.get_planes_snapshot()
        rules = snapshot[PlaneType.RULE]
        beliefs = snapshot[PlaneType.BELIEF]
        
        print(f"    Rule Count: {len(rules)}")
        print(f"    Belief Count: {len(beliefs)}")
        
        # Log specific category values if they exist
        for r in rules:
            cat = r.metadata.get("class", "none")
            print(f"    [Rule] {cat}: {r.content}")
        for b in beliefs:
            cat = b.metadata.get("class", "none")
            if cat != "general":
                print(f"    [Belief] {cat}: {b.content}")
        print("-" * 30)

    # Final Verification Assertions (Conceptual)
    final_rules = engine.manager.get_entries(PlaneType.RULE)
    final_beliefs = engine.manager.get_entries(PlaneType.BELIEF)
    
    print("\n=== FINAL MEMORY STATE ===\n")
    for r in final_rules:
        print(f"RULE: {r.metadata.get('class')}: {r.content}")
    for b in final_beliefs:
        if b.metadata.get("class") != "general":
            print(f"BELIEF: {b.metadata.get('class')}: {b.content}")

if __name__ == "__main__":
    asyncio.run(long_form_stress_test())
