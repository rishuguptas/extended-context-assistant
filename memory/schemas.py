from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field
import uuid

class PlaneType(str, Enum):
    CONVERSATION = "conversation"
    BELIEF = "belief"
    RULE = "rule"
    EXECUTION = "execution"

class IntentType(str, Enum):
    STORAGE = "storage"      # For facts/rules
    RETRIEVAL = "retrieval"  # For questions/queries
    RESEARCH = "research"    # Story 2.11: External lookup required
    EXECUTION = "execution"  # For task requests
    GENERAL = "general"      # Regular conversation
    META = "meta"            # Conversational control (retry, continue, ignore)

class VerificationStatus(str, Enum):
    TENTATIVE = "tentative"
    VERIFIED = "verified"
    FAILED = "failed"
    CONFLICT = "conflict"

class MemoryEntry(BaseModel):
    model_config = {"arbitrary_types_allowed": True}
    
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    content: Any = None
    provenance: Optional[str] = None
    verification_status: VerificationStatus = VerificationStatus.TENTATIVE
    metadata: Dict[str, Any] = Field(default_factory=dict)

class ConversationEntry(MemoryEntry):
    role: str # user or assistant
    
class BeliefEntry(MemoryEntry):
    confidence: float = 1.0 # 0.0 to 1.0

class RuleEntry(MemoryEntry):
    scope: str = "global" # global or context-specific

class ExecutionStatus(str, Enum):
    PENDING = "pending"
    IN_PROGRESS = "in-progress"
    COMPLETED = "completed"
    FAILED = "failed"

class ExecutionEntry(MemoryEntry):
    status: ExecutionStatus = ExecutionStatus.PENDING
    goal: str
    plan: List[str] = Field(default_factory=list)

class ExtractionAnalysis(BaseModel):
    """Structured output from SemanticExtractor."""
    intent: List[str]  # Changed to list for compound intents (e.g., STORAGE + EXECUTION)
    rules: List[str] = Field(default_factory=list)
    beliefs: List[str] = Field(default_factory=list)
    tasks: List[str] = Field(default_factory=list)

class PlaneState(BaseModel):
    version: str = "1.0"
    entries: List[Union[ConversationEntry, BeliefEntry, RuleEntry, ExecutionEntry, MemoryEntry]] = Field(default_factory=list)
