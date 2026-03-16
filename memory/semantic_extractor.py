import json
import logging
from typing import Dict, Any, List
from agents.llm_client import OllamaClient

logger = logging.getLogger(__name__)

class SemanticExtractor:
    """
    LLM-powered extractor for intent and 4-Plane memory entities.
    Fulfills Story 2.10 (Intent) and Story 1.1 (Memory Upgrade).
    """
    
    def __init__(self, client: OllamaClient = None):
        self.client = client or OllamaClient()
        self.system_prompt = self._get_system_prompt()

    def _get_system_prompt(self) -> str:
        return (
            "You are the 'Semantic Analysis Module' for the BMAD 4-Plane Memory system.\n"
            "Your goal is to extract Intent(s), Rules, Beliefs, and Tasks from user input.\n\n"
            "=== INTENT DEFINITIONS ===\n"
            "RESEARCH: Use this whenever the user asks for INFORMATION they don't have, or asks to FIND/SEARCH for something.\n"
            "  - Examples: 'Find accommodation', 'Search for python tips', 'Who is...', 'Tell me about...'\n"
            "  - MANDATORY for any discovery request.\n"
            "STORAGE: Use this when the user provides constraints, preferences, or facts to REMEMBER.\n"
            "  - Examples: 'My budget is 5k', 'I like homestays', 'I am a developer'\n"
            "RETRIEVAL: Use this when the user asks about what was SAID EARLIER or asks for history.\n"
            "  - Examples: 'What did I say about budget?', 'Look in my history for...'\n\n"
            "=== CRITICAL DISTINCTIONS ===\n"
            "RULES = Persistent constraints/preferences extracted from the input.\n"
            "  - ALWAYS extract factual constraints ('Manali', '5000 rupees') as rules even if it's a research query.\n\n"
            "TASKS = The specific action requested.\n"
            "  - Examples: 'Find accommodation in Manali'\n\n"
            "=== RULE EXTRACTION STRATEGY ===\n"
            "1. IDENTIFY every constraint (budget, location, date, style).\n"
            "2. SPLIT into atomic facts.\n"
            "3. PREFERENCE LOGIC: 'X over Y' -> 'preference: X'.\n\n"
            "=== EXAMPLES ===\n"
            "Input: 'help me find accommodation under 5000 rupees in Manali for the 24-26 January, I prefer homestays over hotels, preferably quaint'\n"
            "Output: {\n"
            "  \"intent\": [\"RESEARCH\", \"STORAGE\"],\n"
            "  \"rules\": [\"budget: 5000 rupees\", \"city: Manali\", \"dates: 24-26 January\", \"preference:accommodation_type: homestays\", \"preference:style: quaint\"],\n"
            "  \"beliefs\": [],\n"
            "  \"tasks\": [\"Find accommodation in Manali\"]\n"
            "}\n\n"
            "Return ONLY raw JSON matching the structure above."
        )

    async def analyze(self, text: str) -> Dict[str, Any]:
        """
        Performs unified analysis on input text.
        Implements Head+Tail windowing (1500+500 chars).
        """
        # Story 1.1 Mitigation: Head+Tail Truncation
        truncated_text = text
        if len(text) > 2000:
            truncated_text = text[:1500] + "\n[... truncated ...]\n" + text[-500:]
            logger.info(f"Input truncated for semantic extraction: {len(text)} -> {len(truncated_text)} chars")

        try:
            # Story 2.10: Semantic Intent Pass + Story 1.1: Memory Extraction
            response = await self.client.chat(
                messages=[
                    {"role": "system", "content": self.system_prompt},
                    {"role": "user", "content": f"Analyze: {truncated_text}"}
                ],
                format="json"
            )
            
            # Extract content from response
            # Ollama returns {"message": {"content": "..."}}
            content = response.get("message", {}).get("content", "{}")
            
            # Handle potential markdown fencing
            if "```json" in content:
                content = content.split("```json")[-1].split("```")[0].strip()
            elif "```" in content:
                content = content.split("```")[-1].split("```")[0].strip()
                
            data = json.loads(content)
            
            # Validation/Defaults/Casting to strings (Story 1.1)
            raw_intent = data.get("intent", ["GENERAL"])
            if isinstance(raw_intent, str):
                raw_intent = [raw_intent]
                
            return {
                "intent": [str(i).upper() for i in raw_intent],
                "rules": [str(r) for r in data.get("rules", [])],
                "beliefs": [str(b) for b in data.get("beliefs", [])],
                "tasks": [str(t) for t in data.get("tasks", [])]
            }
            
        except Exception as e:
            logger.error(f"Semantic Extraction Failed: {e}")
            # Fallback to general intent No Memory
            return {"intent": "GENERAL", "rules": [], "beliefs": [], "tasks": []}

    async def extract_intents(self, text: str) -> List[str]:
        """
        [STORY 2.15] Dedicated method for intent extraction.
        Wraps analyze() and strictly returns a list of intent strings.
        Prevents NoneType errors significantly.
        """
        try:
            from memory.schemas import IntentType
            result = await self.analyze(text)
            intents = result.get("intent", [])
            
            # Ensure list format
            if isinstance(intents, str):
                intents = [intents]
            
            # Convert strings to IntentType
            validated_intents = []
            for i in intents:
                try:
                    # [EMELIA FIX] Ensure we match against item values (lowercase)
                    val = i.lower() if isinstance(i, str) else i.value.lower()
                    if any(val == item.value for item in IntentType):
                        validated_intents.append(IntentType(val))
                    else:
                        validated_intents.append(IntentType.GENERAL)
                except:
                    validated_intents.append(IntentType.GENERAL)
                    
            if not validated_intents:
                return [IntentType.GENERAL]
                
            return validated_intents
            
        except Exception as e:
            logger.error(f"extract_intents wrapper failed: {e}")
            from memory.schemas import IntentType
            return [IntentType.GENERAL]
