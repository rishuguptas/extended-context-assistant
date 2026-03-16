import json
import asyncio
import io
import sys
import os
from agents.llm_client import OllamaClient

class ExtendedRLMValidator:
    def __init__(self, model="llama3.1-tools:latest"):
        self.client = OllamaClient(model=model)

    def parse_md_chat(self, filepath):
        """Naive parser for different MD chat export formats"""
        with open(filepath, 'r') as f:
            lines = f.readlines()
        
        history = []
        current_role = None
        current_content = []
        
        for line in lines:
            # Format A: ### User Input / ### Planner Response
            if "### User Input" in line:
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "user"
                current_content = []
            elif "### Planner Response" in line or "### Assistant Response" in line:
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "assistant"
                current_content = []
            # Format B: User said: / ChatGPT said:
            elif "You said:" in line:
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "user"
                current_content = []
            elif "ChatGPT said:" in line:
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "assistant"
                current_content = []
            # Format C: assistant: / user:
            elif line.lower().startswith("assistant:"):
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "assistant"
                current_content = [line.split(":", 1)[1]]
            elif line.lower().startswith("user:"):
                if current_role: history.append({"role": current_role, "content": "\n".join(current_content).strip()})
                current_role = "user"
                current_content = [line.split(":", 1)[1]]
            else:
                current_content.append(line)
        
        if current_role:
            history.append({"role": current_role, "content": "\n".join(current_content).strip()})
            
        # Filter out empty entries
        history = [msg for msg in history if msg["content"]]
        return history

    async def sub_llm_query(self, prompt, context):
        """The 'Map' step handled by the system"""
        sub_resp = await self.client.chat([
            {"role": "system", "content": "You are a specialized fact extractor. Answer ONLY based on the context provided. If not found, say 'Not found'."},
            {"role": "user", "content": f"Context: {context}\n\nTask: {prompt}"}
        ])
        return sub_resp.get("message", {}).get("content", "Not found")

    async def deep_history_search(self, query, history):
        """The Hardened Black-Box Tool simulation"""
        print(f"System: Searching for '{query}' in {len(history)} messages using Context Windows...")
        
        # 1. Filter with Keywords
        keywords = [k.lower() for k in query.split() if len(k) > 3]
        hit_indices = [i for i, m in enumerate(history) if any(k in m["content"].lower() for k in keywords)]
        
        if not hit_indices:
             # Try phatic fallback (last 10)
             hit_indices = list(range(max(0, len(history)-10), len(history)))
        
        print(f"System: Found {len(hit_indices)} hit points. Extracting with Context Windows...")
        
        findings = []
        # Deduplicate indices that are neighbors
        merged_clusters = []
        if hit_indices:
            current_cluster = [hit_indices[0]]
            for i in hit_indices[1:]:
                if i <= current_cluster[-1] + 2: # Within 2 turns
                    current_cluster.append(i)
                else:
                    merged_clusters.append(current_cluster)
                    current_cluster = [i]
            merged_clusters.append(current_cluster)

        for cluster in merged_clusters[:8]: # Analyze top 8 clusters
            # Create a "Context Window" (Turn N +/- 1)
            start_idx = max(0, cluster[0] - 1)
            end_idx = min(len(history), cluster[-1] + 2)
            
            window_content = []
            for j in range(start_idx, end_idx):
                window_content.append(f"[{history[j]['role']}]: {history[j]['content']}")
            
            context_block = "\n\n".join(window_content)
            
            prompt = (
                f"You are a HIGH-PRECISION fact extractor. Your task is to find the answer to: '{query}'\n"
                "RULES:\n"
                "1. If the answer is a list (e.g. layers, rules), EXPORT ALL ITEMS.\n"
                "2. If the answer is in a table, RECONSTRUCT THE TABLE ROW.\n"
                "3. Use exact technical terms from the text.\n"
                "4. If not found, say 'NOT_FOUND'."
            )
            
            fact = await self.sub_llm_query(prompt, context_block)
            if "NOT_FOUND" not in fact:
                findings.append(f"Cluster @ Turn {cluster[0]}:\n{fact}")
        
        return "\n---\n".join(findings) if findings else "No specific context found."

    async def run_scenario(self, sid, filepath, query, expected_needle):
        print(f"\n>>> SCENARIO {sid}: {query}")
        history = self.parse_md_chat(filepath)
        print(f"Parsed {len(history)} messages from {os.path.basename(filepath)}")
        
        # Tool call simulation
        search_results = await self.deep_history_search(query, history)
        
        # Main Agent response simulation
        messages = [
            {"role": "system", "content": "You are a helpful assistant. Use the results from the history search tool to answer the user."},
            {"role": "user", "content": f"History Search Results:\n{search_results}\n\nQuestion: {query}"}
        ]
        
        resp = await self.client.chat(messages)
        final_answer = resp.get("message", {}).get("content", "")
        print(f"FINAL ANSWER: {final_answer}")
        
        passed = expected_needle.lower() in final_answer.lower()
        print(f"RESULT: {'✅ PASS' if passed else '❌ FAIL'}")
        return passed

async def main():
    validator = ExtendedRLMValidator()
    
    # Ensure the 1.3MB dump is accounted for
    DUMP_FILE = "/tmp/conversation_dump.txt"
    
    scenarios = [
        # Original 4 (1.3MB Data)
        ("RLM-BB-01", DUMP_FILE, "What downstream service is responsible for conveyancing?", "Optima"),
        ("RLM-BB-02", DUMP_FILE, "What are the output rules for 'MODE B' implementation?", "headings/order/names"),
        ("RLM-BB-03", DUMP_FILE, "What is the stated target P95 end-to-end latency?", "3s"),
        ("RLM-BB-04", DUMP_FILE, "Identify the four spec layers defined in the operating model.", "Story-Level"),
        
        # Extended 3 (Downloads Data)
        ("RLM-BB-05", "/Users/ishu.guptathoughtworks.com/Downloads/Long conversations/RLM_ollama_2.md", 
         "What was the budget for the trip session?", "5000"),
        ("RLM-BB-06", "/Users/ishu.guptathoughtworks.com/Downloads/Long conversations/rlm-ollama.md", 
         "What location was mentioned in the pizza/hotel troubleshooting?", "Mussoorie"),
        ("RLM-BB-07", "/Users/ishu.guptathoughtworks.com/Downloads/Long conversations/rlm-ollama.md", 
         "What was the final suggested fix for Llama 3.1 tool calling?", "api_type")
    ]
    
    results = []
    for sid, fp, q, n in scenarios:
        if os.path.exists(fp):
            res = await validator.run_scenario(sid, fp, q, n)
            results.append(res)
        else:
            print(f"Skipping {sid}: File {fp} not found.")
            results.append(False)
        
    print("\n" + "="*50)
    print(f"INTEGRATED BLACK-BOX RLM SUMMARY: {sum(results)}/{len(results)} Passed")
    print("="*50)

if __name__ == "__main__":
    asyncio.run(main())
