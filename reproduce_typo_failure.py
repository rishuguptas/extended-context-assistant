import asyncio
from memory.semantic_extractor import SemanticExtractor

async def main():
    extractor = SemanticExtractor()
    # Exact user query with typos
    query = "help me find an accomodation under 5000 rupees in Manali for the 24-26 January for a afamily of four with kids aged 5 & 10, I prefer homestays over hotels, preferably quaint"
    
    print(f"Analyzing with typos: {query}")
    analysis = await extractor.analyze(query)
    print("\nRules extracted:")
    for r in analysis.get("rules", []):
        print(f"- {r}")

if __name__ == "__main__":
    asyncio.run(main())
