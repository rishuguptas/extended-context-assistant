import asyncio
import json
import logging
import os
import sys
import httpx
from typing import List, Dict, Any, Optional
from datetime import datetime

# Ensure we can import from project root
sys.path.append(os.getcwd())
from agents.llm_client import OllamaClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FullPipelineProto")

import os

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY", "your_tavily_api_key_here")

class FullPipelineProto:
    def __init__(self, ollama_model: str = "llama3.1-local:latest"):
        self.client = OllamaClient(model=ollama_model)
        self.claim_registry = []

    # --- STAGE 0: Intent Identification ---
    async def identify_intent(self, user_query: str) -> str:
        prompt = f"""
        Classify the intent of this query: '{user_query}'
        
        Options:
        - RESEARCH: Searching the web for facts, prices, news, or deep info.
        - TASK: Modifying files, running commands, or specific actions.
        - CHAT: General conversation, greeting, or meta-talk.
        
        Return ONLY one word: RESEARCH, TASK or CHAT.
        """
        response = await self.client.chat([{"role": "user", "content": prompt}])
        intent = response.get("message", {}).get("content", "").strip().upper()
        if "RESEARCH" in intent: return "RESEARCH"
        if "TASK" in intent: return "TASK"
        return "CHAT"

    # --- STAGE 0.1: Constraint Extraction (Rules Plane) ---
    async def extract_constraints(self, user_query: str) -> Dict[str, Any]:
        prompt = f"""
        Extract search constraints from this query: '{user_query}'
        Return a JSON object with: budget, dates, location, family_size, preferences.
        """
        response = await self.client.chat([{"role": "user", "content": prompt}], format="json")
        content = response.get("message", {}).get("content", "{}")
        try:
            # Clean JSON
            if "```" in content:
                content = content.split("```")[1]
                if content.startswith("json"): content = content[4:].strip()
            return json.loads(content)
        except:
            return {}

    # --- STAGE 1: Web Search (Tavily) ---
    async def search_tavily(self, query: str) -> List[Dict[str, Any]]:
        url = "https://api.tavily.com/search"
        payload = {
            "api_key": TAVILY_API_KEY,
            "query": query,
            "search_depth": "basic",
            "max_results": 5
        }
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30.0)
            response.raise_for_status()
            results = response.json().get("results", [])
            for i, r in enumerate(results):
                print(f"DEBUG: Search Result {i+1} Snippet -> {r.get('content')[:150]}...")
            return results

    # --- STAGE 2: RAG (Semantic Filtering) ---
    async def rank_results(self, results: List[Dict[str, Any]], query: str) -> List[Dict[str, Any]]:
        print("--- RAG: Ranking Results by Utility ---")
        scored_results = []
        for res in results:
            prompt = f"On a scale of 0-1, is this text relevant for answering '{query}'? Return only the number.\nText: {res.get('content')}"
            resp = await self.client.chat([{"role": "user", "content": prompt}])
            try:
                score_str = resp.get("message", {}).get("content", "0").strip()
                # Extract digits and dot
                score = float(''.join(c for c in score_str if c.isdigit() or c == '.'))
            except:
                score = 0.5
            res["utility_score"] = score
            scored_results.append(res)
        
        return sorted(scored_results, key=lambda x: x["utility_score"], reverse=True)

    # --- STAGE 2: Deep Extraction (Tavily Extract) ---
    async def extract_tavily(self, url: str) -> str:
        api_url = "https://api.tavily.com/extract"
        payload = {
            "api_key": TAVILY_API_KEY,
            "urls": [url]
        }
        print(f"[STAGE 2] Deep Extracting from: {url}")
        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(api_url, json=payload, timeout=60.0)
                response.raise_for_status()
                results = response.json().get("results", [])
                if results:
                    content = results[0].get("raw_content") or results[0].get("content") or ""
                    print(f" -> Extracted {len(content)} characters.")
                    return content
                return ""
            except Exception as e:
                logger.error(f"Tavily Extract error: {e}")
                return ""

    # --- STAGE 3: Atomic Extraction (Distillation) ---
    async def atomic_extract(self, content: str, url: str, query: str) -> List[Dict[str, Any]]:
        # Using a smaller chunk for local LLM stability
        chunk = content[:1500]
        
        prompt = f"""
        Extract EXACT facts (prices, names, dates) about: {query}
        SOURCE: {url}
        CONTEXT:
        {chunk}

        INSTRUCTION: Return a JSON list: [{{"entity": "...", "value": "...", "source": "{url}"}}]
        If no facts found, return []. No intro/outro.
        """
        for attempt in range(2): # Simple retry on error
            try:
                response = await self.client.chat([{"role": "user", "content": prompt}], format="json")
                res_content = response.get("message", {}).get("content", "[]")
                print(f"DEBUG: Raw Extraction Snippet (Attempt {attempt+1}) -> {res_content[:150]}...")
                
                # Robust cleaning
                if "```" in res_content:
                    res_content = res_content.split("```")[1]
                    if res_content.startswith("json"):
                        res_content = res_content[4:].strip()
                
                decoded = json.loads(res_content)
                if isinstance(decoded, dict):
                    if "entities" in decoded: decoded = decoded["entities"]
                    elif "results" in decoded: decoded = decoded["results"]
                    elif "claims" in decoded: decoded = decoded["claims"]
                    else: decoded = [decoded]
                
                if not isinstance(decoded, list): return []
                
                valid_claims = []
                for c in decoded:
                    if isinstance(c, dict) and ("entity" in c or "value" in c):
                        c.setdefault("entity", "Unknown")
                        c.setdefault("value", "N/A")
                        c["source"] = url
                        valid_claims.append(c)
                return valid_claims
            except Exception as e:
                logger.warning(f"Extraction attempt {attempt+1} failed: {e}")
                await asyncio.sleep(1)
        return []

    # --- STAGE 4: Conflict Resolution (Arbiter) ---
    def resolve_conflicts(self, registry: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        resolved = {}
        for claim in registry:
            if not isinstance(claim, dict):
                continue
            entity = claim.get("entity", "Unknown")
            value = claim.get("value", "N/A")
            
            # Key for deduplication/conflict detection
            key = entity.lower().strip()
            
            if key not in resolved:
                resolved[key] = claim
            else:
                # Potential conflict
                if str(resolved[key]["value"]) != str(value):
                    print(f"DEBUG: Conflict for {entity} -> {resolved[key]['value']} VS {value}")
                    # Keep both for synthesis to resolve
                    resolved[f"{key}_conflict_{len(resolved)}"] = claim
        return list(resolved.values())

    # --- STAGE 5: Synthesis ---
    async def synthesize_final(self, resolved_claims: List[Dict[str, Any]], query: str) -> str:
        prompt = f"""
        QUERY: {query}
        VERIFIED FACTS: {json.dumps(resolved_claims)}

        INSTRUCTION: Provide a holistic, precise response. 
        Note any contradictions found across different sources.
        Cite sources by URL.
        """
        response = await self.client.chat([{"role": "user", "content": prompt}])
        return response.get("message", {}).get("content", "")

async def main():
    proto = FullPipelineProto()
    user_query = "help me find an accomodation under 5000 rupees in Manali for the 24-26 January for a family of four with kids aged 5 & 10, I prefer homestays over hotels, preferably quaint"
    
    print(f"\n[USER QUERY]: {user_query}")
    
    # 0. Intent
    intent = await proto.identify_intent(user_query)
    print(f"[STAGE 0] Intent Identified: {intent}")
    intent = "RESEARCH" # FORCING FOR PROTOTYPE DEMO
    
    # 0.1 Constraints (Rules Plane)
    print(f"[STAGE 0.1] Extracting Constraints (Rules Plane)...")
    constraints = await proto.extract_constraints(user_query)
    print(f"DEBUG: Rules Plane -> {json.dumps(constraints, indent=2)}")

    # 1. Search (Basic Depth)
    print(f"[STAGE 1] Searching Tavily (basic depth)...")
    results = await proto.search_tavily(user_query)
    print(f"Found {len(results)} results.")

    # 2. RAG Filtering
    ranked = await proto.rank_results(results, user_query)
    top_results = ranked[:3]
    
    # 3. Extraction (Distillation)
    print(f"[STAGE 2] Atomic Extraction (Multi-Source)...")
    for res in top_results:
        url = res.get('url')
        print(f" -> Processing: {url}")
        content = await proto.extract_tavily(url)
        if not content: content = res.get('content', '')

        # Pass constraints to distillation to ensure adherence
        claims = await proto.atomic_extract(content, url, f"Extract items matching: {json.dumps(constraints)}")
        proto.claim_registry.extend(claims)
    
    print(f"Total claims captured: {len(proto.claim_registry)}")

    # 4. Conflict Resolution
    print(f"[STAGE 3] Conflict Resolution...")
    resolved = proto.resolve_conflicts(proto.claim_registry)
    
    # 5. Synthesis
    print(f"[STAGE 4] Final Synthesis...")
    # Pass original constraints to synthesis for final check
    final_output = await proto.synthesize_final(resolved, f"{user_query}\nConstraints: {json.dumps(constraints)}")
    
    print(f"\n--- FINAL SYSTEM RESPONSE ---\n")
    print(final_output)

if __name__ == "__main__":
    asyncio.run(main())
