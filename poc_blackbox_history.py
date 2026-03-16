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

class BlackBoxRLM:
    def __init__(self, model="llama3.1-tools:latest"):
        self.client = OllamaClient(model=model)

    async def sub_llm_query(self, prompt, context):
        """Map step: Managed by System"""
        sub_resp = await self.client.chat([
            {"role": "system", "content": "You are a specialized fact extractor. Answer ONLY based on the context provided. If not found, say 'Not found'."},
            {"role": "user", "content": f"Context: {context}\n\nTask: {prompt}"}
        ])
        return sub_resp.get("message", {}).get("content", "Not found")

    async def deep_history_search(self, query, history):
        """
        The Black-Box Tool logic (to be added to RLMTools)
        """
        print(f"System: Executing deep_history_search for '{query}'...")
        
        # 1. Filter (Simple keyword match for POC, can be more complex)
        keywords = [k.lower() for k in query.split() if len(k) > 3]
        hits = []
        for msg in history:
             if any(k in msg["content"].lower() for k in keywords):
                 hits.append(msg)
        
        print(f"System: Found {len(hits)} candidate messages. Extracting facts...")
        
        # 2. Map & Reduce
        findings = []
        for i, hit in enumerate(hits[:10]): # Limit for POC speed
            fact = await self.sub_llm_query(f"Extract the specific answer to: {query}", hit["content"])
            if "not found" not in fact.lower():
                findings.append(f"Result {i+1} from {hit['role']}: {fact}")
        
        if not findings:
            return "No specific information found in history."
        
        return "\n---\n".join(findings)

    async def run_scenario(self, scenario_id, query, expected_needle, history):
        print(f"\n>>> RUNNING SCENARIO: {scenario_id} - {query}")
        
        # Turn 1: Simulate the Agent CALLING the tool
        # In real Manus, this would be a tool_call. 
        # Here we simulate the tool providing the "Black-Box" result.
        
        search_result = await self.deep_history_search(query, history)
        
        # Turn 2: Final Synthesis
        system_prompt = "You are a helpful assistant. Use the following historical findings to answer the user's question."
        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Historical Findings:\n{search_result}\n\nUser Question: {query}"}
        ]
        
        final_resp = await self.client.chat(messages)
        final_text = final_resp.get("message", {}).get("content", "")
        print(f"FINAL ANSWER: {final_text}")
        
        passed = expected_needle.lower() in final_text.lower()
        print(f"RESULT: {'✅ PASS' if passed else '❌ FAIL'}")
        return passed

async def main():
    history = load_history()
    bb = BlackBoxRLM()
    
    scenarios = [
        ("RLM-BB-01", "What downstream service is responsible for conveyancing?", "Optima"),
        ("RLM-BB-02", "What are the output rules for 'MODE B' implementation?", "headings/order/names"),
        ("RLM-BB-03", "What is the stated target P95 end-to-end latency?", "3s"),
        ("RLM-BB-04", "Identify the four spec layers defined in the operating model.", "Journey Spec")
    ]
    
    results = []
    for sid, q, n in scenarios:
        res = await bb.run_scenario(sid, q, n, history)
        results.append(res)
        
    print("\n" + "="*50)
    print(f"BLACK-BOX RLM TEST SUMMARY: {sum(results)}/{len(results)} Passed")
    print("="*50)

if __name__ == "__main__":
    asyncio.run(main())
