import logging
import json
from typing import Dict, Any, List, Optional
from .llm_client import OllamaClient
from memory.engine import MemoryEngine
from memory.schemas import PlaneType, BeliefEntry, ConversationEntry, IntentType
from .citation_manager import CitationManager

logger = logging.getLogger(__name__)

class ManusAgent:
    def __init__(self, memory_engine: MemoryEngine, llm_client: OllamaClient):
        self.memory = memory_engine
        self.llm = llm_client
        self.max_turns = 10 # Story 6.3 safety limit
        self.citations = CitationManager()

    async def chat(self, user_message: str, thread_id: str = "main") -> Dict[str, Any]:
        """
        Processes a user message through the Manus cognitive loop with ReAct tool calling.
        """
        # 1. Intent Extraction & Initial Storage
        # This updates the memory planes with things found in the user's message.
        turn_info = await self.memory.process_turn(user_message)
        intents = turn_info.get("intents", [])
        primary_task_id = turn_info.get("primary_task_id")
        
        # [STORY 2.15] Robustness: Deterministic Check for Retry
        # If LLM failed to classify "retry" as META, we catch it here.
        low_msg = user_message.lower().strip()
        retry_keywords = ["retry", "try again", "start over", "continue", "ignore"]
        if any(k == low_msg for k in retry_keywords) or (len(low_msg) < 50 and "retry" in low_msg):
            if IntentType.META not in intents:
                logger.info(f"Deterministic Fallback: Forcing META intent for '{user_message}'")
                intents.insert(0, IntentType.META) # Insert at 0 to make it primary
        
        # [STORY 2.15] Smart Retry Logic
        # If intent is META (retry/continue), backtrack to find substantive context
        retry_context = ""
        if IntentType.META in intents and hasattr(self, '_resolve_retry_context'):
             # We need the FULL history for backtracking, not just the prompt list
             full_history = self.memory.manager.get_entries(PlaneType.CONVERSATION)
             retry_context = await self._resolve_retry_context(full_history)
             if retry_context:
                 user_message = f"{user_message}\n(Context: User requested retry of: '{retry_context}')"
                 logger.info(f"Smart Retry Triggered. Context injected: {retry_context[:50]}...")
                 
                 # [CRITICAL UPDATE] Inherit intents from the original context
                 # This ensures RESEARCH/EXECUTION steering logic applies to the retry
                 context_intents = await self.memory.extractor.extract_intents(retry_context)
                 if context_intents:
                     # Filter out GENERAL from context if it exists, to prioritize substantive intents
                     substantive = [i for i in context_intents if i != IntentType.GENERAL]
                     if substantive:
                         intents.extend(substantive)
                         # [EMELIA FIX] STORY 2.15: If we inherited a query, ensure RESEARCH flag triggers verification
                         if (IntentType.RETRIEVAL in substantive or IntentType.RESEARCH in substantive) and IntentType.RESEARCH not in intents:
                             intents.append(IntentType.RESEARCH)
                             logger.info("Upgraded inherited RETRIEVAL to RESEARCH for retry verification.")
                         else:
                             logger.info(f"Inherited intents from retry context: {[i.value for i in substantive]}")

        # Recalculate flags based on updated intents
        is_research = IntentType.RESEARCH in intents
        primary_intent = intents[0].value if intents else "general"

        # 2. Context Retrieval (RLM-Augmented Prompt - Story 6.2)
        system_prefix = self.memory.get_contextual_prompt_prefix()
        
        # Story 2.11: Mark Prior Knowledge as Untrusted for RESEARCH
        untrusted_notice = ""
        if is_research:
            untrusted_notice = "\nCRITICAL: This is a RESEARCH task. Your internal training data is UNTRUSTED and likely contains obsolete or fake details. You MUST verify all facts via 'web_search' or 'extract_web_content'. Do NOT provide placeholders like '[Johnson Orchards]' unless you have actually retrieved them from a tool in THIS turn."

        sources_prompt = f"AVAILABLE SOURCES:\n{self.citations.get_source_map()}" if self.citations._url_to_index else "No sources registered yet. You MUST use tools to find and register sources before citing them."

        system_prompt = f"""You are Manus, a persistent, goal-directed local assistant. 
Use the provided context to inform your response. Do not repeat constraints unless asked.

{system_prefix}
Your goal is to be helpful, accurate, and respect the active rules.{untrusted_notice}

=== CITATION REQUIREMENTS ===
- If you use external search results or extracted content, you MUST cite them.
- Format: [N] where N is the index from the 'AVAILABLE SOURCES' list below.
- ALWAYS use the markdown link format `[Label](URL)` for full URLs you provide in your response.
- Use the FULL, DEEP URL (e.g., https://site.com/page/section or https://booking.com/hotel/id) provided by the tool.
- Do NOT simplify URLs to the domain level (e.g., do not use https://booking.com if a deeper link is available).
- Do NOT output bare URLs outside of the [N] or [Label](URL) format.
- Use index-based citations [N] for brevity in the middle of sentences.

{sources_prompt}


- CRITICAL: Use 'deep_history_search' for any knowledge required from more than 10 turns ago. Always search the archive if memory is insufficient.
- PROTOCOL DISCIPLINE: You are STRICTLY FORBIDDEN from generating your own Python code for history retrieval. You MUST use the provided 'deep_history_search' tool.
- CRITICAL: When a tool returns a result, you MUST prioritize that information in your response. 
If an archive search returns a fact, state it clearly.

=== RESPONSE STYLE ===
- Provide a direct, factual answer (the 'gist') based on your findings.
- DO NOT summarize your internal process or narrate your actions (e.g., avoid "I searched for...", "I used the tool to find...").
- Just provide the information the user asked for, grounded by inline citations [N] or markdown links [Label](URL).
"""
        
        # 3. Tool Preparation
        tools = self.memory.tools.get_tool_definitions()
        
        # [EMELIA FIX] STORY 2.15: Increased context window for retry loops
        recent_entries = self.memory.manager.get_entries(PlaneType.CONVERSATION)[-10:]
        history_context = []
        for entry in recent_entries:
            role = "assistant" if entry.role == "assistant" else "user"
            history_context.append({"role": role, "content": str(entry.content)})

        messages = [
            {"role": "system", "content": system_prompt}
        ] + history_context + [
            {"role": "user", "content": user_message}
        ]
        
        history = messages.copy()
        execution_log = f"INTENTS IDENTIFIED: {[i.value.upper() for i in intents]}\n"
        logger.info(execution_log.strip())
        
        # 4. ReAct Loop (Story 6.3)
        for turn in range(self.max_turns):
            logger.info(f"Manus Turn {turn + 1}/{self.max_turns}")
            execution_log += f"Turn {turn + 1}: Reasoning...\n"
            
            try:
                llm_result = await self.llm.chat(history, tools=tools)
                message = llm_result.get("message", {})
                content = message.get("content") or ""
                tool_calls = message.get("tool_calls", [])
                
                # [EMELIA FIX] STORY 2.7: Capture reasoning more robustly
                import re
                thoughts = re.findall(r'<(?:thought|reasoning)>(.*?)</(?:thought|reasoning)>', content, re.DOTALL | re.IGNORECASE)
                if not thoughts:
                    # Capture everything before the first code block or the whole content if no code
                    thought_preview = content.split("```")[0].strip()
                else:
                    thought_preview = " ".join(t.strip() for t in thoughts)

                if thought_preview:
                    # Truncate for log if too longly detailed
                    log_entry = thought_preview[:400] + "..." if len(thought_preview) > 400 else thought_preview
                    execution_log += f"  > Thought: {log_entry}\n"
                
                # Story 6.6: Hallucination Prevention (Strict Tool Enforcement)
                hallucination_indicators = [
                    "i found", "i've found", "based on my search", "based on the search results", 
                    "here are some", "available at", "i have used", "i am using", "using the tool",
                    "retrieved information", "i've retrieved", "according to", "one option is",
                    "priced at", "starting from", "offers", "provides", "conducted a search",
                    "searched through", "various sources", "booking.com/hotel", "starting at", "beginning at"
                ]
                is_claiming_facts = any(ind in content.lower() for ind in hallucination_indicators)
                
                # [STORY 2.16] Subsequent intent identification logic
                # This ensures we see how the model's intent evolves after seeing tool results
                # in the previous turn.
                turn_intents = await self.memory.extractor.extract_intents(content) if content else intents
                execution_log += f"  > Intent Analysis (Re-evaluated): {[i.value.upper() for i in turn_intents]}\n"
                
                # Check for research/retrieval intents
                # Fulfills Story 2.11 & 6.6: Research, Retrieval, and even Storage (for factual preferences)
                # are considered fact-seeking if they lead to ungrounded claims.
                is_fact_seeking = any(i in turn_intents for i in [IntentType.RESEARCH, IntentType.RETRIEVAL, IntentType.STORAGE])

                if turn < 3 and not tool_calls:
                    # Steering Logic: If aiming for research/facts but no tools used
                    # We are more aggressive now: any claim of facts without tools in a fact-seeking context is rejected.
                    
                    # [STORY 2.17] Detect "Faked" Tool Mentions
                    # If the model says "I will use web_search" or "I have searched" but tool_calls is empty
                    tool_names = ["web_search", "extract_content", "deep_history_search", "query_rule_plane", "query_belief_plane"]
                    faked_tools = [t for t in tool_names if t in content.lower() and not tool_calls]
                    
                    if (is_fact_seeking and is_claiming_facts) or (is_claiming_facts and not intents) or faked_tools:
                        reason = "factual response without grounding" if not faked_tools else f"faked tool calls: {faked_tools}"
                        steering_msg = (
                            f"SAFETY GAP: You are providing information but haven't used any tools. "
                            f"Specifically, I detected: {reason}. "
                            "You are STRICTLY FORBIDDEN from narrating tool use in text without producing a physical tool block. "
                            "You MUST use the actual tool functions NOW to verify these specific claims. "
                            "YOUR PREVIOUS RESPONSE WAS INTERCEPTED AND REJECTED. TRY AGAIN WITH ACTUAL TOOL CALLS."
                        )
                        history.append({"role": "user", "content": steering_msg})
                        execution_log += f"SAFETY GATE (Turn {turn}): Detected {reason}. Rejected.\n"
                        logger.warning(f"Manus Agent Steering at turn {turn+1}: {reason}")
                        
                        # Update UI with the rejection reason
                        if primary_task_id:
                            await self.memory.update_task_status(primary_task_id, "running", execution_log)
                        continue

                # Add assistant message to history
                history.append(message)
                
                # [STORY 2.16] Log Tool Calls and Results
                if tool_calls:
                    for i, call in enumerate(tool_calls):
                        func = call.get("function", {})
                        name = func.get("name")
                        args = func.get("arguments")
                        execution_log += f"  > Tool Call {i+1}: {name}({args})\n"
                    
                    # Update UI before tool execution
                    if primary_task_id:
                        await self.memory.update_task_status(primary_task_id, "running", execution_log)
                    # Final response generated
                    execution_log += "Final response generated.\n"
                    
                    # Store assistant response in memory (as provenance for discoveries)
                    # [FIX] Persist execution log for Trace Viewer (Story 6.6)
                    self.memory.manager.add_entry(
                        PlaneType.CONVERSATION, 
                        ConversationEntry(
                            content=content, 
                            role="assistant",
                            metadata={"execution_log": execution_log}
                        )
                    )
                    
                    # 5. Consolidate Discoveries (Story 6.5)
                    await self._consolidate_discoveries(content, history)

                    # [EMELIA FIX] LIVE TRACE: Final completion update
                    if primary_task_id:
                        await self.memory.update_task_status(primary_task_id, "completed", execution_log)
                    
                    # [STORY 2.4] Clear history context after use
                    self.memory.clear_transient_history_context()
                    
                    # 6. Append References (Story 6.7)
                    raw_references = self.citations.render_references()
                    final_response = content + raw_references
                    
                    # [EMELIA FIX] STORY 2.7: Ensure final response is a 'gist'
                    if "Thought:" in final_response:
                        final_response = final_response.split("Thought:")[-1].strip()
                    elif "Reasoning:" in final_response:
                        final_response = final_response.split("Reasoning:")[-1].strip()

                    # [EMELIA FIX] STORY 2.7: Post-process inline citations [N] to be clickable [[N]](URL)
                    import re
                    def replace_citation(match):
                        idx_str = match.group(1)
                        try:
                            idx = int(idx_str)
                            url = self.citations.get_url_for_index(idx)
                            if url:
                                return f"[[{idx}]]({url})"
                        except:
                            pass
                        return match.group(0)
                    
                    final_response = re.sub(r'\[(\d+)\]', replace_citation, final_response)
                    
                    # [EMELIA FIX] STORY 2.7: Catch parenthesized bare URLs and markdown-ify them
                    # (https://...) -> [https://...](https://...)
                    final_response = re.sub(r'\((https?://[^\s)]+)\)', r'([\1](\1))', final_response)

                    return {
                        "response": final_response,
                        "intent": primary_intent,
                        "metadata": {
                            "model": self.llm.model,
                            "turns": turn + 1,
                            "execution_log": execution_log,
                            "system_prompt_used": system_prompt,
                            "intents": [i.value for i in intents]
                        }
                    }
                
                # Handle Tool Calls
                execution_log += f"  > Tool calls detected: {[tc.get('function', {}).get('name') for tc in tool_calls]}\n"
                
                # Update UI before tool execution
                if primary_task_id:
                    await self.memory.update_task_status(primary_task_id, "running", execution_log)

                for tool_call in tool_calls:
                    function_name = tool_call.get("function", {}).get("name")
                    arguments = tool_call.get("function", {}).get("arguments", {})
                    
                    # Convert arguments from string to dict if necessary (some models do this)
                    if isinstance(arguments, str):
                        try:
                            arguments = json.loads(arguments)
                        except:
                            pass
                            
                    logger.info(f"Executing tool: {function_name} with {arguments}")
                    execution_log += f"  > Executing {function_name}({arguments})...\n"
                    
                    # Heartbeat before execution
                    if primary_task_id:
                        await self.memory.update_task_status(primary_task_id, "running", execution_log)
                        
                    tool_result = await self.memory.tools.execute_tool(function_name, arguments)
                    
                    # [EMELIA FIX] Log tool result summary for grounding
                    result_summary = str(tool_result)[:300] + "..." if len(str(tool_result)) > 300 else str(tool_result)
                    execution_log += f"  > Tool Result: {result_summary}\n"
                    
                    # Add tool result to history
                    history.append({
                        "role": "tool",
                        "content": json.dumps(tool_result),
                        "tool_call_id": tool_call.get("id") # Some APIs require this
                    })

                    # [STORY 6.7] Source Registration
                    self._register_citation_sources(function_name, tool_result)
                    
                    # [EMELIA FIX] LIVE TRACE: Heartbeat update after tool execution
                    if primary_task_id:
                        await self.memory.update_task_status(primary_task_id, "running", execution_log)
                    
            except Exception as e:
                logger.error(f"Manus Agent ReAct error at turn {turn+1}: {e}")
                execution_log += f"ERROR: {str(e)}\n"
                return {
                    "response": f"I encountered an error during my reasoning process: {str(e)}",
                    "intent": primary_intent,
                    "metadata": {"error": str(e), "execution_log": execution_log}
                }
            finally:
                # [STORY 2.4] Ensure context is cleared
                self.memory.clear_transient_history_context()
        
        # turn limit exceeded
        execution_log += "MAX_TURNS exceeded. Halting.\n"
        return {
            "response": "I'm sorry, I reached my reasoning limit for this request. Could you please simplify your question?",
            "intent": primary_intent,
            "metadata": {
                "error": "MAX_TURNS_EXCEEDED",
                "turns": self.max_turns,
                "execution_log": execution_log
            }
        }

    async def _consolidate_discoveries(self, response_text: str, history: List[Dict[str, Any]]):
        """
        [STORY 6.5] Extracts potential beliefs from the response and verifies them 
        against the tool results in history.
        """
        # 1. Look for potential beliefs in the response
        # We use a prefix to help the extractor recognize it as a collection of facts
        discovery_prefix = "EXTRACTED_FACTS: "
        analysis = await self.memory.extractor.analyze(discovery_prefix + response_text)
        
        logger.info(f"[DEBUG] Extraction Analysis Result: {json.dumps(analysis)}") # DEBUG LOG

        # Story 1.1: Re-extracted Facts promotion
        beliefs_content = analysis.get("beliefs", [])
        if not beliefs_content:
            logger.info("[DEBUG] No beliefs found in analysis.")
            return

        beliefs = [BeliefEntry(content=b, provenance=response_text) for b in beliefs_content]

        # 2. Extract tool evidence context (for possible future enhanced audit)
        evidence_summary = ""
        for msg in history:
            if msg.get("role") == "tool":
                evidence_summary += f"\n[SOURCE]: {msg.get('content')}"

        for belief in beliefs:
            # Set provenance to the tools called
            tool_names = []
            for msg in history:
                if msg.get("tool_calls"):
                    for tc in msg["tool_calls"]:
                        tool_names.append(tc.get("function", {}).get("name"))
            
            belief.provenance = "Consolidated from tools: " + ", ".join(set(filter(None, tool_names)))
            
            # 3. Run Audit
            # Note: Auditor currently checks ConversationPlane.
            # In Story 6.5, it should technically check tool results too.
            status = self.memory.auditor.audit_entry(belief)
            logger.info(f"[DEBUG] Belief Audit Status for '{belief.content}': {status}") # DEBUG LOG
            belief.verification_status = status
            
            # 4. Store
            if status == "verified" or status == "tentative":
                self.memory.manager.add_entry(PlaneType.BELIEF, belief)
                logger.info(f"Discovered and stored {status} belief: {belief.content}")

    async def _resolve_retry_context(self, history: List[ConversationEntry]) -> Optional[str]:
        """
        [STORY 2.15] Smart Retry Backtracking
        Scans history in reverse to find len(last substantive user request.
        Constraint: Max 20 turns lookback.
        """
        from memory.schemas import IntentType
        
        # Reverse iterate, skipping the most recent (which is the current Retry command)
        # Note: 'history' here comes from memory manager
        
        # Heuristic: Backtrack limit
        # [STORY 2.15] Increased limit to 1000 to handle massive retry loops (180+ turns)
        limit = 1000
        count = 0
        
        for entry in reversed(history):
            if count >= limit:
                break
            count += 1
            
            if entry.role != "user":
                continue
                
            content = entry.content.lower().strip()
            
            # [EMELIA FIX] STORY 2.15: Optimized Backtracking Heuristic
            # 1. Skip if it's explicitly in the noise list (lowercase matching)
            noise = ["retry", "try again", "continue", "ignore", "hello", "hi", "ok", "thanks", "start over", "debug", "persistence check"]
            if any(n == content for n in noise):
                continue
                
            # 2. Heuristic: Skip short turns (< 40 chars) unless they are questions or contain keywords
            is_substantive = len(content) > 40 or "?" in content or any(kw in content for kw in ["find", "search", "research", "lookup"])
            
            if not is_substantive:
                continue
                
            return entry.content
            
        return None

    def _register_citation_sources(self, tool_name: str, result: Any):
        """
        Extracts URLs and Titles from tool results to populate the CitationManager.
        """
        if not result or not isinstance(result, dict):
            return

        if tool_name == "web_search":
            # Extract URLs from snippets
            for item in result.get("result", []):
                if isinstance(item, dict) and item.get("url"):
                    self.citations.register_url(item.get("url"), item.get("title"))
        elif tool_name == "extract_web_content":
            # Extract URLs from successful extractions
            for item in result.get("results", []):
                if isinstance(item, dict) and item.get("source"):
                    self.citations.register_url(item.get("source"), item.get("title"))
