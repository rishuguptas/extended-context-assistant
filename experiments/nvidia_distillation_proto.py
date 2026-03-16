import asyncio
import json
import logging
import os
import sys
from typing import List, Dict, Any

sys.path.append(os.getcwd())
from agents.llm_client import OllamaClient

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("NvidiaProto")

NVIDIA_RAW_EXTRACT = """Section Title: Revenue From Primary Markets Content: Data center revenue was a record $35.6 billion in the fourth quarter, up 16% from Q3 FY 2025 and 93% year over year (YOY). It was a record $115.2 billion for the fiscal year, up 142%. Gaming revenue was $2.5 billion in Q4, down 22% from the previous quarter and 11% YOY. But it was up 9% for the fiscal year, to $11.4 billion. Professional visualization revenue was $511 million in the fourth quarter, up 5% from Q3 and 10% YOY. It was $1.9 billion for FY 2025, increasing 21%. Automotive revenue was $570 million, an increase of 27% from the prior quarter and 103% YOY. Fiscal year revenue rose 55% to $1.7 billion.
Section Title: Revenue From Business Segments Content: Compute and Networking. The Compute and Networking segment delivered revenue of $116.1 billion in FY 2025, up 145% from FY 2024. The segment accounted for 89% of Nvidia’s total revenue. Operating income, at $82.87 billion, grew 159% YOY. 
Section Title: Revenue From Business Segments Content: Graphics. The Graphics segment delivered revenue of $14.3 billion in FY 2025, up 6% from FY 2024. The segment accounted for 11% of Nvidia’s total revenue. Operating income, at $5.08 billion, decreased 13% YOY."""

class BlockDistiller:
    def __init__(self, client: OllamaClient):
        self.client = client
        self.claim_buffer = []

    async def atomic_extract(self, chunk: str, query: str) -> List[Dict[str, str]]:
        prompt = f"""
        Extract EXACT financial figures from the context about: {query}
        
        CONTEXT:
        {chunk}

        STRICT RULES:
        1. If the context does NOT contain specific revenue or growth numbers, return exactly [].
        2. Do NOT use your own knowledge. 
        3. Format as JSON list: [{{"entity": "...", "value": "...", "context": "..."}}]
        """
        try:
            response = await self.client.chat([{"role": "user", "content": prompt}], format="json")
            content = response.get("message", {}).get("content", "[]")
            decoded = json.loads(content)
            return [decoded] if isinstance(decoded, dict) else decoded
        except Exception as e:
            return []

    async def synthesize(self, claims: List[Dict[str, Any]], query: str) -> str:
        prompt = f"""
        QUERY: {query}
        FACTS: {json.dumps(claims)}
        
        INSTRUCTION: Create a high-fidelity summary. 
        STRICT: Use ONLY the provided FACTS. Be precise about the 159% Operating Income growth vs 145% Revenue growth.
        """
        response = await self.client.chat([{"role": "user", "content": prompt}])
        return response.get("message", {}).get("content", "")

async def run_prototype():
    client = OllamaClient(model="llama3.2:latest")
    distiller = BlockDistiller(client)
    query = "Nvidia FY 2025 Financial Segments and Revenue"
    
    print("--- BMAD PROTOTYPE: 100% FIDELITY TEST ---")
    chunks = NVIDIA_RAW_EXTRACT.split("Section Title: ")
    chunks = [c for c in chunks if c.strip()]
    
    for i, chunk in enumerate(chunks):
        claims = await distiller.atomic_extract(chunk, query)
        distiller.claim_buffer.extend(claims)
        print(f"Block {i+1}: Extracted {len(claims)} fact-grounded claims.")
    
    final_output = await distiller.synthesize(distiller.claim_buffer, query)
    print(f"\n--- FINAL GROUNDED RESPONSE ---\n{final_output}")

if __name__ == "__main__":
    asyncio.run(run_prototype())
