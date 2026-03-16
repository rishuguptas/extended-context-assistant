import logging
from typing import Dict, Any, List, Optional
import yaml
import os

# RLM Implementation inspired by: https://github.com/alexzhang13/rlm
# Architecture: Recursive Language Modeling with Plane-based Memory

from .plane_manager import PlaneManager
from .semantic_extractor import SemanticExtractor
from .schemas import PlaneType, IntentType, ConversationEntry, RuleEntry, BeliefEntry, ExecutionEntry
from .context_util import ContextUtil
from .rlm_protocol import RLMProtocol
from .summarizer import Summarizer
from tools.rlm_tools import RLMTools
from .document_processor import DocumentProcessor
from .cove_auditor import CoveAuditor
from agents.planning_service import PlanningService
from .intelligence_manager import IntelligenceManager
import yaml
import os

logger = logging.getLogger(__name__)

class MemoryEngine:
    def __init__(self, storage_root: str = "_storage", session_id: str = "default", thread_id: str = "main", soft_limit: int = 4000):
        self.storage_root = storage_root
        self.session_id = session_id
        self.thread_id = thread_id
        self.soft_limit = soft_limit
        self.manager = PlaneManager(storage_root, session_id, thread_id)
        self.extractor = SemanticExtractor()
        self.context_util = ContextUtil(soft_limit=soft_limit)
        self.rlm = RLMProtocol(self.manager)
        self.summarizer = Summarizer(mock=True)
        self.doc_processor = DocumentProcessor()
        self.auditor = CoveAuditor(self.manager)
        self.intelligence = IntelligenceManager()
        self.tools = RLMTools(self.rlm, self.intelligence, engine=self)
        self.planner = PlanningService() # Story 6.1

        # [STORY 9.1] System Control Panel Config
        self.config = {
            "safety_gating": True,    # REQ-SAF-001
            "auto_summary": True,     # Story 2.1
            "auditory_alerts": True,  # Story 5.8
            "search_rotation": True,  # Story 7.1
            "tavily_api_key": None
        }
        
        # Load from config.yaml if exists [STORY 6.4]
        if os.path.exists("config.yaml"):
            try:
                with open("config.yaml", "r") as f:
                    cfg = yaml.safe_load(f)
                    if cfg and "tavily" in cfg:
                        self.config["tavily_api_key"] = cfg["tavily"].get("api_key")
                        logger.info("Loaded Tavily API Key from config.yaml")
            except Exception as e:
                logger.error(f"Failed to load config.yaml: {e}")

    def index_file(self, file_path: str):
        """
        Indexes a local document and stores its content chunks in the Belief Plane.
        """
        entries = self.doc_processor.process_file(file_path)
        for entry in entries:
            self.manager.add_entry(PlaneType.BELIEF, entry)

    def switch_thread(self, new_thread_id: str):
        self.thread_id = new_thread_id
        self.manager = PlaneManager(self.storage_root, self.session_id, self.thread_id)
        self.rlm = RLMProtocol(self.manager)
        self.tools = RLMTools(self.rlm)

    def purge_history(self):
        """
        [STORY 11.3] Clears all memory planes for the current thread.
        """
        logger.info(f"Purging all history for thread: {self.thread_id}")
        for plane_type in PlaneType:
            self.manager.clear_plane(plane_type)
        
        # Clear local distillation buffer as well
        if hasattr(self, 'intelligence'):
            self.intelligence.vector_buffer.clear()

    async def process_turn(self, user_text: str):
        # 1. Analyze and Store raw conversation
        analysis = await self.extractor.analyze(user_text)
        
        # Map list of string intents to IntentType enums
        intents = []
        for i_str in analysis.get("intent", ["GENERAL"]):
            try:
                intents.append(IntentType(i_str.lower()))
            except ValueError:
                intents.append(IntentType.GENERAL)

        # Store Conversation
        self.manager.add_entry(PlaneType.CONVERSATION, ConversationEntry(content=user_text, role="user"))

        # 2. Extract and Store Memory (Story 1.1, 1.6, 1.9)
        # Process Rules with Intelligent Parsing
        import re
        
        def parse_compound_rule(rule_text: str):
            """
            Intelligently parse compound rules into separate rules.
            Examples:
            - "location: Manali and dates: Jan 24-26" → ["location: Manali", "dates: Jan 24-26"]
            - "kids_ages: 5 and 10" → ["kids_ages: 5 and 10"] (single rule)
            """
            # Pattern: detect "key1: value1 and key2: value2"
            compound_pattern = r':\s*([^:]+)\s+(and|or|but)\s+(\w+)\s*:\s*(.+)'
            match = re.search(compound_pattern, rule_text, re.IGNORECASE)
            
            if match:
                # Extract components
                value1 = match.group(1).strip()
                connector = match.group(2)
                key2 = match.group(3)
                value2 = match.group(4).strip()
                
                # Get key1 from original rule
                key1 = rule_text.split(':', 1)[0].strip()
                
                logger.info(f"Splitting compound rule: '{rule_text}' → ['{key1}: {value1}', '{key2}: {value2}']")
                return [f"{key1}: {value1}", f"{key2}: {value2}"]
            
            # Not a compound rule - return as-is
            return [rule_text]
        
        for rule_text in analysis.get("rules", []):
            # Basic validation
            if ':' not in rule_text:
                logger.warning(f"Rejecting rule without colon: {rule_text}")
                continue
            
            # Check for anti-patterns (JSON, tasks, questions only - NOT compound rules)
            anti_patterns = [
                r'^\{.*\}$',  # JSON objects
                r'^\[.*\]$',  # JSON arrays
                r'^(search|find|look for|get|fetch|query)\s',  # Task verbs
                r'^(how|what|where|when|why|who)\s',  # Question words
            ]
            
            is_anti_pattern = False
            for pattern in anti_patterns:
                if re.match(pattern, rule_text.strip(), re.IGNORECASE):
                    logger.warning(f"Rejecting anti-pattern rule: {rule_text}")
                    is_anti_pattern = True
                    break
            
            if is_anti_pattern:
                continue
            
            # Parse compound rules (this may return 1 or more rules)
            parsed_rules = parse_compound_rule(rule_text)
            
            for parsed_rule in parsed_rules:
                # Extract category from the parsed rule
                parts = parsed_rule.split(':', 2) # Support up to 2 colons for category (e.g. preference:style)
                if len(parts) < 2:
                    logger.warning(f"Rejecting malformed rule: {parsed_rule}")
                    continue
                
                # If it's a preference or project sub-key, include it in the category
                if len(parts) >= 3 and parts[0].strip().lower() in ["preference", "project", "user", "belief"]:
                    category = f"{parts[0].strip()}:{parts[1].strip()}"
                else:
                    category = parts[0].strip()
                
                # Validate category format (alphanumeric with optional colons, underscores, dashes)
                if not re.match(r'^[a-zA-Z][a-zA-Z0-9_:-]*$', category):
                    logger.warning(f"Rejecting rule with invalid category format: {parsed_rule}")
                    continue

                rule_entry = RuleEntry(content=parsed_rule, provenance=user_text)
                rule_entry.metadata["class"] = category
                
                # Ledger Deconfliction: Atomic Replacement
                self.manager.remove_entries_by_metadata(PlaneType.RULE, "class", category)
                
                # CoVe Audit
                rule_entry.verification_status = self.auditor.audit_entry(rule_entry)
                self.manager.add_entry(PlaneType.RULE, rule_entry)

        # Process Beliefs (Atomic Deduplication)
        belief_taxonomy = ["belief:state", "project:domain", "user:expertise", "belief", "project", "user"]
        for belief_text in analysis.get("beliefs", []):
            category = "general"
            clean_content = belief_text
            
            for t_cat in belief_taxonomy:
                if belief_text.lower().startswith(t_cat + ":"):
                    category = t_cat
                    clean_content = belief_text[len(t_cat)+1:].strip()
                    break

            belief_entry = BeliefEntry(content=belief_text if category != "general" else clean_content, provenance=user_text)
            belief_entry.metadata["class"] = category

            # Deduplication for specific categories
            if category != "general":
                self.manager.remove_entries_by_metadata(PlaneType.BELIEF, "class", category)

            belief_entry.verification_status = self.auditor.audit_entry(belief_entry)
            self.manager.add_entry(PlaneType.BELIEF, belief_entry)

        # Process Tasks
        active_rules = [r.content for r in self.manager.get_entries(PlaneType.RULE)]
        for task_text in analysis.get("tasks", []):
            exec_entry = ExecutionEntry(content=task_text, goal=task_text, provenance=user_text)
            
            # [STORY 6.1] Constraint-Checked Planning
            if IntentType.EXECUTION in intents:
                plan = self.planner.generate_plan(exec_entry.content, active_rules)
                exec_entry.content += "\n[PLAN]:\n" + "\n".join(plan)
            
            exec_entry.verification_status = self.auditor.audit_entry(exec_entry)
            self.manager.add_entry(PlaneType.EXECUTION, exec_entry)

        self.trigger_rolling_summary()
        
        # Return intents and the ID of the primary task created (if any)
        primary_task_id = None
        for task_text in analysis.get("tasks", []):
             # Just pick the first one as primary for now
             # Entries are added to manager, we can't easily get the ID back without a manager update 
             # but we can look it up or generate it deterministically if we knew it.
             # Actually, manager.add_entry returns nothing.
             pass
             
        # Look up the most recent execution entry
        execs = self.manager.get_entries(PlaneType.EXECUTION)
        if execs:
            primary_task_id = execs[-1].id

        return {
            "intents": intents,
            "primary_task_id": primary_task_id
        }

    def trigger_rolling_summary(self):
        all_conv = self.manager.get_entries(PlaneType.CONVERSATION)
        truncated = self.context_util.get_compaction_plan(all_conv)
        if len(truncated) < len(all_conv):
            truncated_ids = {e.id for e in truncated}
            to_summarize = [e for e in all_conv if e.id not in truncated_ids]
            summary_belief = self.summarizer.create_belief_summary(to_summarize)
            if len(to_summarize) > 0:
                self.manager.add_entry(PlaneType.BELIEF, summary_belief)

    def get_planes_snapshot(self):
        return {plane_type: self.manager.get_entries(plane_type) for plane_type in PlaneType}

    def get_contextual_prompt_prefix(self) -> str:
        rules = self.manager.get_entries(PlaneType.RULE)
        beliefs = self.manager.get_entries(PlaneType.BELIEF)
        prefix = "CORE CONTEXT (RLM Retrieval):\n"
        if rules:
            prefix += "Active Rules/Constraints:\n"
            for r in rules:
                prefix += f"- {r.content}\n"
        if beliefs:
            prefix += "Key Beliefs/Facts/Summaries:\n"
            for b in beliefs:
                prefix += f"- {b.content}\n"
        
        # [STORY 2.4] Hybrid History Result Injection
        if hasattr(self, '_transient_history_context') and self._transient_history_context:
            prefix += "\nHISTORY RETRIEVAL RESULTS (Black-Box):\n"
            prefix += self._transient_history_context + "\n"
            
        return prefix

    def set_transient_history_context(self, context: str):
        """Sets temporary history findings for the very next prompt."""
        self._transient_history_context = context

    def clear_transient_history_context(self):
        self._transient_history_context = None

    def get_state_of_play_summary(self) -> str:
        tasks = self.manager.get_entries(PlaneType.EXECUTION)
        rules = self.manager.get_entries(PlaneType.RULE)
        summary = "--- STATE OF PLAY ---\n"
        pending_tasks = [t for t in tasks if t.status != "completed"]
        if pending_tasks:
            summary += "Pending Tasks:\n"
            for t in pending_tasks:
                summary += f"- [{t.status}] {t.content}\n"
        else:
            summary += "No pending tasks.\n"
        if rules:
            summary += "Active Constraints:\n"
            for r in rules:
                summary += f"- {r.content}\n"
        return summary

    def get_truncated_history(self) -> list:
        all_conv = self.manager.get_entries(PlaneType.CONVERSATION)
        return self.context_util.get_compaction_plan(all_conv)

    async def update_task_status(self, task_id_or_content: str, status: str, result_content: str = None):
        """
        [STORY 6.2] Updates a task's status and verifies any resulting insights.
        """
        # 1. Find the task
        tasks = self.manager.get_entries(PlaneType.EXECUTION)
        target = None
        for t in tasks:
            if t.id == task_id_or_content or task_id_or_content in t.content:
                target = t
                break
        
        if not target:
            return False, "Task not found"

        # 2. Update Status and Content (for audit)
        target.status = status
        if result_content:
            if status == "running":
                # For live trace updates, we replace or handle carefully
                # Extract the base goal to keep it clean if needed
                target.content = f"{target.goal}\n\n[LIVE TRACE]:\n{result_content}"
            else:
                target.content += f"\n[RESULT]: {result_content}"
        
        # 3. If result provides new knowledge, Audit and Store
        if status == "completed" and result_content:
            from .schemas import BeliefEntry
            
            # Simple extraction: treat entire result as a potential belief
            # In a real system, we'd use the Extractor here too.
            belief = BeliefEntry(
                content=result_content,
                provenance=f"Execution Result of Task: {target.content}"
            )
            
            # Stage R: Conflict Resolution
            current_beliefs = [b.content for b in self.manager.get_entries(PlaneType.BELIEF)]
            conflicts = await self.intelligence.resolve_conflicts([{"entity": "result", "value": result_content}], current_beliefs)
            
            if conflicts:
                logger.warning(f"Conflicts detected during task completion: {conflicts}")
                # For now, we flag them but still promote the verified part of the insight
                # or store the conflict itself as a belief.
                target.content += f"\n[CONFLICTS]: {conflicts}"

            # CoVe Audit
            verification = self.auditor.audit_entry(belief)
            belief.verification_status = verification
            
            if verification == "verified":
                self.manager.add_entry(PlaneType.BELIEF, belief)
                return True, f"Task updated and belief verification: {verification}. Conflicts: {len(conflicts)}"
            else:
                 return True, f"Task updated but belief failed verification: {verification}"
                 
        return True, "Task updated"
