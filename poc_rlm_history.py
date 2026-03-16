import json
import asyncio
import io
import sys
from agents.llm_client import OllamaClient

# 1. Load the REAL history
HISTORY_FILE = "/tmp/conversation_dump.txt"

def load_history():
    try:
        with open(HISTORY_FILE, 'r') as f:
            text = f.read()
            
        lines = text.split("\n")
        history = []
        current_chunk = []
        role = "user"
        
        for line in lines:
            if line.strip() == "You said:" or line.strip() == "ChatGPT said:":
                if current_chunk:
                    history.append({"role": role, "content": "\n".join(current_chunk)})
                    current_chunk = []
                role = "user" if "You said" in line else "assistant"
            else:
                current_chunk.append(line)
        if current_chunk:
             history.append({"role": role, "content": "\n".join(current_chunk)})
        return history
    except Exception as e:
        print(f"Error loading history: {e}")
        return []

class RLMRunner:
    def __init__(self, model="llama3.1-tools:latest"):
        self.client = OllamaClient(model=model)

    async def llm_query(self, prompt, context):
        """Map step: Ask model to extract fact from context"""
        sub_resp = await self.client.chat([
            {"role": "system", "content": "You are a specialized fact extractor. Answer ONLY based on the context provided. If not found, say 'Not found'."},
            {"role": "user", "content": f"Context: {context}\n\nTask: {prompt}"}
        ])
        return sub_resp.get("message", {}).get("content", "Not found")

    async def run_scenario(self, scenario_id, query, expected_needle, history):
        print(f"\n>>> RUNNING SCENARIO: {scenario_id} - {query}")
        
        system_prompt = """You are an intelligent agent with access to a Python REPL.
You have a variable `history` (List[Dict]) containing a VERY LARGE conversation log.
SCHEMA: history = [{"role": "...", "content": "..."}]

**RECURSIVE PROTOCOL**:
1. SEARCH: Write python to find relevant message chunks.
2. ANALYZE: For each relevant messsage, use `llm_query(prompt, context)` to find the specific fact.
3. SYNTHESIZE: Combine the results of your sub-queries into a final answer.

**CRITICAL**: STOP generation after the FIRST code block. DO NOT guess results.
"""
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": query}
        ]

        # Turn 1: Search
        response = await self.client.chat(messages)
        content = response.get("message", {}).get("content", "")
        
        if "```python" in content:
            code = content.split("```python")[1].split("```")[0].strip()
            print(f"Agent Step 1 (Code):\n{code}")
            
            # Internal execution loop for sub-calls
            results_log = []
            
            # We mock 'llm_query' as a callback that we await outside if needed, 
            # but for simplicity in POC we'll handle it inside by monkeypatching the globals 
            # and running it in an async-friendly way.
            
            async def execute_repl(code, history):
                inner_results = []
                # Define a wrapper that we can use in exec
                # We'll use a queue or similar if this was complex, but for POC we'll just run it.
                
                async def _sub_call(p, c):
                    return await self.llm_query(p, c)

                # Simplified: The Agent should probably just map manually or we provide a helper
                def repl_query(p, c):
                    # Busy wait/run in loop
                    loop = asyncio.get_event_loop()
                    return loop.run_until_complete(_sub_call(p, c))

                exec_globals = {
                    "history": history,
                    "llm_query": repl_query,
                    "print": lambda x: inner_results.append(str(x))
                }
                
                try:
                    exec(code, exec_globals)
                except Exception as e:
                    inner_results.append(f"Error: {e}")
                return "\n".join(inner_results)

            repl_output = await execute_repl(code, history)
            print(f"REPL Results:\n{repl_output[:500]}...")
            
            # Turn 2: Synthesize
            messages.append({"role": "assistant", "content": content})
            messages.append({"role": "user", "content": f"REPL RESULT:\n{repl_output}\n\nWhat is the final answer?"})
            
            final_resp = await self.client.chat(messages)
            final_text = final_resp.get("message", {}).get("content", "")
            print(f"FINAL ANSWER: {final_text}")
            
            passed = expected_needle.lower() in final_text.lower()
            print(f"RESULT: {'✅ PASS' if passed else '❌ FAIL'}")
            return passed
        return False

async def main():
    history = load_history()
    runner = RLMRunner()
    scenarios = [
        ("RLM-QA-01", "What downstream service is responsible for conveyancing?", "Optima"),
        ("RLM-QA-02", "What are the output rules for 'MODE B' implementation?", "headings/order/names"),
        ("RLM-QA-03", "What is the stated target P95 end-to-end latency?", "3s"),
        ("RLM-QA-04", "Identify the four spec layers defined in the operating model.", "Journey Spec")
    ]
    
    results = []
    for sid, q, n in scenarios:
        res = await runner.run_scenario(sid, q, n, history)
        results.append(res)
        
    print("\n" + "="*50)
    print(f"BMM-RLM-STRESS-TEST SUMMARY: {sum(results)}/{len(results)} Passed")
    print("="*50)

if __name__ == "__main__":
    # Avoid nested loop issue
    asyncio.run(main())
