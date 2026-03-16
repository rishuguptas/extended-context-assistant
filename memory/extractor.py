import re
from typing import Dict, List, Optional, Tuple
from .schemas import PlaneType, MemoryEntry, ConversationEntry, BeliefEntry, RuleEntry, ExecutionEntry, ExecutionStatus, IntentType


class IntentClassifier:
    def classify(self, text: str) -> IntentType:
        cleaned = text.lower().strip()
        
        # Retrieval indicators: ?, what, where, how, who, why, find (without "to")
        # Exclude common greetings from retrieval
        greetings = ["hello", "hi", "hey", "how are you"]
        is_greeting = any(g in cleaned for g in greetings)
        
        if not is_greeting and ("?" in cleaned or any(word in cleaned for word in ["what ", "where ", "who ", "why ", "how ", "can you ", "tell me ", "show me ", "find ", "looking for "])):
            return IntentType.RETRIEVAL
            
        # Storage indicators: rule:, budget is, fact:, I want to remember
        if any(indicator in cleaned for indicator in ["rule:", "budget is", "fact:", "remember that", "belief:", "prefer", "preferably"]):
            return IntentType.STORAGE
            
        # Execution indicators: to find, run, search, scrape
        if any(indicator in cleaned for indicator in ["perform ", "execute ", "run ", "scan "]):
            return IntentType.EXECUTION
            
        return IntentType.GENERAL

class SimpleExtractor:
    def extract(self, text: str) -> Tuple[IntentType, Dict[PlaneType, List[MemoryEntry]]]:
        intent = IntentClassifier().classify(text)
        results = {
            PlaneType.CONVERSATION: [ConversationEntry(content=text, role="user")],
            PlaneType.BELIEF: [],
            PlaneType.RULE: [],
            PlaneType.EXECUTION: []
        }
        
        # Rule Extraction
        # 1. Explicit Rules
        rule_match = re.search(r"(?:my )?rule(?: is|:)?\s*(.*)", text, re.IGNORECASE)
        if rule_match and "budget" not in text.lower():
             if "rule" in text.lower():
                 results[PlaneType.RULE].append(RuleEntry(content=rule_match.group(1).strip(), provenance=text))
        
        # 2. Budget Rule
        budget_match = re.search(r"budget (?:is|to|:|of|now|is now) (?:exactly )?([\$\d,]+)", text, re.IGNORECASE)
        if budget_match:
            results[PlaneType.RULE].append(RuleEntry(
                content=f"Budget: {budget_match.group(1)}", 
                provenance=text,
                metadata={"class": "budget"}
            ))

        # 3. Preference Extraction (NEW)
        # Matches: "I prefer X over Y", "preferably X", "preference is X"
        prefer_match = re.search(r"(?:I )?prefer\s+([\w\s]+)(?:\s+over\s+([\w\s]+))?", text, re.IGNORECASE)
        if prefer_match:
            content = f"Preference: {prefer_match.group(1).strip()}"
            if prefer_match.group(2):
                content += f" over {prefer_match.group(2).strip()}"
            results[PlaneType.RULE].append(RuleEntry(content=content, provenance=text, metadata={"class": "preference"}))
            
        preferably_match = re.search(r"preferably\s+([\w\s]+)", text, re.IGNORECASE)
        if preferably_match:
             results[PlaneType.RULE].append(RuleEntry(content=f"Preference: {preferably_match.group(1).strip()}", provenance=text, metadata={"class": "preference"}))

        # 4. Date/Travel Constraints (Simple Heuristic for now)
        # Matches: "for the 24-26 January"
        date_match = re.search(r"(?:for|on) the ([\d]+(?:-[\d]+)?\s+[A-Za-z]+)", text, re.IGNORECASE)
        if date_match:
             results[PlaneType.RULE].append(RuleEntry(content=f"Date Constraint: {date_match.group(1)}", provenance=text, metadata={"class": "temporal"}))

        # Belief Extraction
        belief_match = re.search(r"(?:fact|belief|discovery|extracted_facts)[:\-]\s*(.*)", text, re.IGNORECASE | re.DOTALL)
        if belief_match:
            results[PlaneType.BELIEF].append(BeliefEntry(content=belief_match.group(1).strip(), provenance=text))
            
        csv_match = re.search(r"(?:scanning|reading|working with) a (CSV file)", text, re.IGNORECASE)
        if csv_match:
            results[PlaneType.BELIEF].append(BeliefEntry(content=csv_match.group(1), provenance=text))
            
        # Execution/Task Extraction
        # Matches: "Perform X", "Research Y", "Search for Z", "to find W"
        task_match = re.search(r"(?:perform|research|search|find|scrape|to find|run)\s+(.*)", text, re.IGNORECASE)
        if task_match:
            results[PlaneType.EXECUTION].append(ExecutionEntry(content=task_match.group(1).strip(), goal=task_match.group(1).strip(), provenance=text))
            
        return intent, results
