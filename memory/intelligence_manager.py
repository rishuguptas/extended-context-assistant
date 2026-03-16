import json
import logging
from typing import List, Dict, Any, Optional
from agents.llm_client import OllamaClient
from memory.vector_buffer import LightweightVectorBuffer

logger = logging.getLogger(__name__)

class IntelligenceManager:
    """
    Orchestrator for the Vincent Path (Intelligence Loop).
    Handles RAG filtering, Distillation (Fact Extraction), and Conflict Resolution.
    """

    def __init__(self, client: OllamaClient = None):
        self.client = client or OllamaClient()
        self.vector_buffer = LightweightVectorBuffer(client=self.client)
        
    async def process_raw_content(self, content: str, source_url: str, query: str) -> Dict[str, Any]:
        """
        Executes the D-E-R loop on raw text content.
        1. Chunk & Index (Stage E)
        2. RAG Filter (Stage E)
        3. Distill Facts (Stage D)
        4. Resolve Conflicts (Stage R)
        """
        logger.info(f"Processing content from {source_url} for query: {query}")
        
        # 1. Chunk & Index
        chunks = self._chunk_text(content)
        metadata = [{"source": source_url, "chunk_id": i} for i in range(len(chunks))]
        await self.vector_buffer.add_documents(chunks, metadata)
        
        # 2. RAG Filter (Fetch top relevant chunks)
        relevant_chunks = await self.vector_buffer.query(query, k=5)
        context = "\n\n".join([c["content"] for c in relevant_chunks])
        
        # 3. Distillation (Stage D)
        facts = await self._distill_facts(context, source_url)
        
        return {
            "source": source_url,
            "raw_length": len(content),
            "relevant_context": context,
            "distilled_facts": facts
        }

    def _chunk_text(self, text: str, chunk_size: int = 1000, overlap: int = 200) -> List[str]:
        """
        Simple overlapping chunking logic.
        """
        chunks = []
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunks.append(text[start:end])
            start += chunk_size - overlap
        return chunks

    async def _distill_facts(self, context: str, source: str) -> List[Dict[str, str]]:
        """
        LLM-powered Stage D: Atomic Fact Extraction.
        """
        system_prompt = (
            "You are a 'Distillation Module' for deep context analysis.\n"
            "Extract ALL atomic facts related to the user's research focus from the provided context.\n"
            "Each fact must be a JSON object with: 'entity', 'value', and 'source'.\n"
            "Source MUST be the URL provided.\n"
            "Be comprehensive but concise. If multiple values exist (e.g. revenue vs segment revenue), extract them all as separate facts.\n"
            "Return a JSON list of objects."
        )
        user_prompt = f"Context from {source}:\n\n{context}\n\nExtract atomic facts:"
        
        try:
            response = await self.client.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                format="json"
            )
            content = response.get("message", {}).get("content", "[]")
            
            # Basic cleanup if not pure JSON
            if "```json" in content:
                content = content.split("```json")[-1].split("```")[0].strip()
            
            facts = json.loads(content)
            if isinstance(facts, dict):
                for key in ["facts", "atomic_facts", "data", "results", "entities"]:
                    if key in facts and isinstance(facts[key], list):
                        return facts[key]
                return [facts]
            
            # If it's a list containing dicts with "entities"
            if isinstance(facts, list) and len(facts) > 0 and isinstance(facts[0], dict):
                if "entities" in facts[0] and isinstance(facts[0]["entities"], list):
                    return facts[0]["entities"]
            
            return facts if isinstance(facts, list) else []
        except Exception as e:
            logger.error(f"Distillation failed: {e}")
            return []

    async def resolve_conflicts(self, new_facts: List[Dict[str, Any]], current_beliefs: List[str]) -> List[Dict[str, Any]]:
        """
        Stage R: Identify contradictions between new findings and existing knowledge.
        """
        if not new_facts or not current_beliefs:
            return []

        system_prompt = (
            "You are a 'Conflict Arbiter'. Compare new facts against existing beliefs.\n"
            "Identify any contradictions or significant discrepancies.\n"
            "Return a JSON list of conflict objects: {'entity': '...', 'new_value': '...', 'belief_value': '...', 'resolution_needed': true/false}.\n"
            "If no conflict exists, return an empty list []."
        )
        user_prompt = f"Existing Beliefs: {current_beliefs}\nNew Facts: {new_facts}\n\nIdentify conflicts:"
        
        try:
            response = await self.client.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                format="json"
            )
            content = response.get("message", {}).get("content", "[]")
            
            if "```json" in content:
                content = content.split("```json")[-1].split("```")[0].strip()

            conflicts = json.loads(content)
            if isinstance(conflicts, dict):
                for key in ["conflicts", "conflict_list", "results"]:
                    if key in conflicts and isinstance(conflicts[key], list):
                        return conflicts[key]
                return []
            return conflicts if isinstance(conflicts, list) else []
        except Exception as e:
            logger.error(f"Conflict resolution failed: {e}")
            return []

    async def promote_facts(self, facts: List[Dict[str, Any]], memory_engine: Any):
        """
        Stage S: Store distilled facts in the Belief Plane.
        """
        from memory.schemas import PlaneType, BeliefEntry
        
        current_beliefs = [b.content for b in memory_engine.manager.get_entries(PlaneType.BELIEF)]
        
        for fact in facts:
            content = f"{fact.get('entity')}: {fact.get('value')}"
            source = fact.get("source", "Unknown Source")
            
            # Check for immediate conflicts
            conflicts = await self.resolve_conflicts([fact], current_beliefs)
            
            belief = BeliefEntry(
                content=content,
                provenance=source
            )
            
            if conflicts:
                belief.verification_status = "conflict"
                belief.metadata["conflicts"] = conflicts
            else:
                # [FIX] Bypass strict conversational grounding for distilled facts.
                # Since these come directly from a validated source URL via extraction, 
                # we accept them as TENTATIVE knowledge rather than failing them for not being in chat yet.
                from memory.schemas import VerificationStatus
                belief.verification_status = VerificationStatus.TENTATIVE
            
            memory_engine.manager.add_entry(PlaneType.BELIEF, belief)
            logger.info(f"Promoted fact to Belief Plane: {content} (Status: {belief.verification_status})")
    async def distill_history(self, context: str, query: str) -> str:
        """
        Story 1.7: Map step for Black-Box History Retrieval.
        Extracts specific facts from a conversation window related to the query.
        """
        system_prompt = (
            "You are a 'Historical Fact Extractor'.\n"
            "Analyze the provided conversation history context.\n"
            "Extract ONLY facts and details that directly answer the user's query.\n"
            "Answer succinctly. If the query cannot be answered from the context, return 'Not found'."
        )
        user_prompt = f"Context (Conversation Window):\n\n{context}\n\nQuery: {query}\n\nExtracted Facts:"
        
        try:
            response = await self.client.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            return response.get("message", {}).get("content", "Not found")
        except Exception as e:
            logger.error(f"Historical distillation failed: {e}")
            return "Error during extraction."
    async def consolidate_history_findings(self, findings: List[Dict[str, Any]], query: str) -> str:
        """
        Story 1.7: Reduce step for Black-Box History Retrieval.
        Synthesizes multiple historical extractions into a single coherent answer.
        """
        if not findings:
            return "No relevant historical facts found."
            
        system_prompt = (
            "You are a 'Historical Intelligence Reconciler'.\n"
            "You will be given a user's query and a list of extracted facts from multiple parts of the conversation history.\n"
            "Your task is to synthesize these facts into a single, definitive, and concise answer for the assistant.\n"
            "If the facts are contradictory, prioritize the most recent ones (based on order provided).\n"
            "If the facts do not answer the query, say 'History search yielded no definitive answer'."
        )
        
        facts_str = ""
        for i, f in enumerate(findings):
            facts_str += f"Finding {i+1}:\n{f['extracted_fact']}\n(Context: {f['original_turn']})\n\n"
            
        user_prompt = f"Query: {query}\n\nEvidence Collected:\n{facts_str}\nConsolidated Answer:"
        
        try:
            response = await self.client.chat(
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ]
            )
            return response.get("message", {}).get("content", "History search yielded no definitive answer")
        except Exception as e:
            logger.error(f"Historical consolidation failed: {e}")
            return "Error during historical synthesis."
