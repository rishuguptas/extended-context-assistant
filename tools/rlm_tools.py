from typing import Dict, Any, List
from memory.rlm_protocol import RLMProtocol
from .search_provider import SearchManager, TavilySearchProvider, MockSearchProvider
from .extraction_provider import TavilyExtractProvider
from memory.intelligence_manager import IntelligenceManager

class RLMTools:
    def __init__(self, rlm: RLMProtocol, intelligence: IntelligenceManager = None, engine: Any = None):
        self.rlm = rlm
        self.intelligence = intelligence or IntelligenceManager()
        self.engine = engine
        # [STORY 6.4] Pull API key from configuration
        tavily_key = None
        if self.engine and hasattr(self.engine, 'config'):
            tavily_key = self.engine.config.get("tavily_api_key")

        # Initialize SearchManager with Tavily and a Backup
        self.search_manager = SearchManager([
            TavilySearchProvider(api_key=tavily_key),
            MockSearchProvider("BackupSearch", fail_rate=0.0)
        ])
        self.extraction_provider = TavilyExtractProvider(api_key=tavily_key)

    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        return [
            {
                "type": "function",
                "function": {
                    "name": "query_rule_plane",
                    "description": "Searches the Rule Plane for specific constraints or project rules.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Keyword to search."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "query_belief_plane",
                    "description": "Searches the Belief Plane for extracted facts or state summaries.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "Keyword to search."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "web_search",
                    "description": "Performs a web search using a robust, multi-provider engine.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The search query."}
                        },
                        "required": ["query"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "extract_web_content",
                    "description": "Extracts full markdown content from one or more URLs.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "urls": {
                                "type": "array", 
                                "items": {"type": "string"},
                                "description": "List of URLs to extract."
                            },
                            "query": {
                                "type": "string",
                                "description": "Optional search focus for RAG-based distillation."
                            }
                        },
                        "required": ["urls"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "deep_history_search",
                    "description": "Searches the full historical archive using a Black-Box Map-Reduce retrieval tool for high-volume context.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "query": {"type": "string", "description": "The specific question or topic to search for in history."}
                        },
                        "required": ["query"]
                    }
                }
            }
        ]

    async def execute_tool(self, name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        if name == "query_rule_plane":
            return self.rlm.fetch_rules(arguments.get("query", ""))
        elif name == "query_belief_plane":
            return self.rlm.fetch_beliefs(arguments.get("query", ""))
        elif name == "web_search":
            try:
                tavily_key = None
                if self.engine and hasattr(self.engine, 'config'):
                    tavily_key = self.engine.config.get("tavily_api_key")
                result = await self.search_manager.execute(arguments.get("query", ""), api_key=tavily_key)
                return {"status": "success", "result": result}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        elif name == "extract_web_content":
            try:
                import json
                urls = arguments.get("urls", [])
                # Handle models that pass a stringified JSON list
                if isinstance(urls, str):
                    import ast
                    urls = urls.strip()
                    if urls.startswith("[") and urls.endswith("]"):
                        try:
                            # Use ast.literal_eval to handle single or double quotes
                            parsed = ast.literal_eval(urls)
                            if isinstance(parsed, list):
                                urls = [str(u) for u in parsed]
                            else:
                                urls = [urls]
                        except:
                            # Fallback to splitting if it's just a comma list
                            urls = [u.strip().strip("'\"") for u in urls[1:-1].split(",")]
                    else:
                        urls = [urls]
                tavily_key = None
                if self.engine and hasattr(self.engine, 'config'):
                    tavily_key = self.engine.config.get("tavily_api_key")

                raw_results = await self.extraction_provider.extract(urls, api_key=tavily_key)
                
                # [STORY 7.3] Cognitive Distillation Loop
                # We process each result through the IntelligenceManager if a query is available
                query = arguments.get("query") # Optional query for RAG focus
                processed_results = []
                for res in raw_results:
                    url = res.get("url")
                    content = res.get("raw_content") or res.get("content")
                    
                    if content and not str(content).startswith("Error:"):
                        # If no query provided, use a generic discovery query
                        search_focus = query or "Key facts and structured data"
                        intelligence_result = await self.intelligence.process_raw_content(content, url, search_focus)
                        # [STORY 7.3] Stage S: Automatic Promotion to Belief Plane
                        if self.engine:
                            await self.intelligence.promote_facts(intelligence_result["distilled_facts"], self.engine)
                        
                        processed_results.append(intelligence_result)
                    else:
                        processed_results.append({"source": url, "error": content})

                return {"status": "success", "results": processed_results}
            except Exception as e:
                return {"status": "error", "message": str(e)}
        elif name == "search_archive" or name == "deep_history_search":
            from memory.archive_searcher import ArchiveSearcher
            from memory.schemas import PlaneType
            
            searcher = ArchiveSearcher(
                storage_root=self.rlm.manager.storage_root,
                session_id=self.rlm.manager.session_id,
                thread_id=self.rlm.manager.thread_id
            )
            
            query = arguments.get("query", "")
            
            # Robustness: Handle models that echo the parameter definition or pass a dict
            if isinstance(query, dict):
                if "value" in query:
                    query = query["value"]
                elif "description" in query or "type" in query:
                    # Echoed definition - return error to force model to retry with a string
                    return {"status": "error", "message": "The 'query' argument must be a string, not a parameter definition dictionary. Please provide a literal search string."}
                else:
                    # Fallback: convert dict to string
                    query = str(query)
            
            if not isinstance(query, str) or not query.strip():
                return {"status": "error", "message": "Tool 'deep_history_search' requires a non-empty string as the 'query' argument."}

            hits = searcher.search(query)
            
            if not hits:
                return {"status": "success", "results": [], "message": "No relevant history found."}
                
            # Story 1.7: Managed Context expansion and Distillation
            # Story 1.7: Managed Context expansion and Distillation
            findings = []
            max_hits = 5 # Safety limit for performance
            
            # Load full entries for windowing (Single Thread Isolation per Story 1.13)
            all_entries = self.rlm.manager.get_entries(PlaneType.CONVERSATION)
            
            for hit in hits[:max_hits]:
                idx = hit["index"]
                
                # Expand context (Turn N +/- 2)
                start = max(0, idx - 2)
                end = min(len(all_entries), idx + 3)
                window_entries = all_entries[start:end]
                
                context_str = ""
                for entry in window_entries:
                    role_label = "User" if entry.role == "user" else "Assistant"
                    context_str += f"{role_label}: {entry.content}\n"
                
                # Turn 0: Fact Extraction (Map)
                extraction = await self.intelligence.distill_history(context_str, query)
                
                if "not found" not in extraction.lower() and extraction.strip():
                    findings.append({
                        "original_turn": context_str,
                        "extracted_fact": extraction,
                        "timestamp": hit["timestamp"]
                    })
            
            # Turn 1: Consolidation (Reduce)
            consolidated_answer = await self.intelligence.consolidate_history_findings(findings, query)
            
            # STORY 2.4: Inject into transient context for the next prompt
            if self.engine:
                self.engine.set_transient_history_context(consolidated_answer)
                
                # Story 1.7 Promotion: Store the finding as a belief so we don't have to deep search again
                if findings:
                    from memory.schemas import PlaneType, BeliefEntry, VerificationStatus
                    belief = BeliefEntry(
                        content=f"History finding for '{query}': {consolidated_answer}",
                        provenance=f"Deep History Search on query: {query}"
                    )
                    belief.verification_status = VerificationStatus.VERIFIED
                    self.engine.manager.add_entry(PlaneType.BELIEF, belief)
            
            return {
                "status": "success", 
                "query": query,
                "consolidated_answer": consolidated_answer,
                "findings_count": len(findings),
                "summary": f"Synthesized answer from {len(findings)} relevant historical windows. Results injected into next prompt context."
            }
        else:
            return {"error": f"Tool {name} not found"}
