# AI Studio Context Bundle

This document contains the consolidated context for the **bmad_new_project**. It includes the Product Requirements Document (PRD), Architecture, Epic Breakdown, Implementation Plan, and QA Metrics Methodology.

All references in this bundle are generalized for **Generic LLMs (including Google AI Studio/Gemini)**, differing from the local-only constraints of the main repository.

---

# 1. Product Requirements Document (PRD)

## 1. Executive Summary

**Objective:** Deliver a proof-of-concept local assistant that maintains long-running conversational context, verifies its inferences (COVe), and supports goal-directed tasks. The POC demonstrates automatic in-thread context preservation and a constrained demo orchestration (dashboard + slides). Agentic orchestration is a separate follow-up phase.

**Alignment:** Enables analysts, PMs, and researchers to conduct multi-session, multi-turn work without repeating constraints, improving productivity and trust.

---

## 2. Problem Statement

Current assistants lose context and constraints over long conversations, causing repeated explanations, decision drift, and wasted time. Professionals performing multi-day work are disproportionately affected.

---

## 3. Product Goals (90-day POC)

- **Context reliability:** The assistant automatically preserves and uses prior constraints within the same conversation thread.
- **Inference safety:** Implement COVe to verify model inferences before memory commits or actions.
- **Basic agentic demo:** Show planner coordination for a demo goal (CSV→dashboard + 6-slide summary) without requiring users to re-state constraints.
- **Trust & transparency:** Provide provenance and editable memory view.

---

## 4. Success Metrics

- **Context retention:** ≥ 92% correct reuse of stored constraints in later turns.
- **Repeat rate reduction:** ≥ 70% reduction in re-explaining for demo flows.
- **Inference correctness (COVe):** ≥ 95% precision for local-source inferences.
- **Demo completion:** ≥ 60% end-to-end success rate for the dashboard+slides scenario.

---

## 5. Target Users & Personas

- **Business Analyst (Primary):** Multi-turn requirement threads; values traceability and editability.
- **Product Manager:** Wants reliable decision continuity and measurable outcomes.
- **Research Analyst:** Needs evidence accumulation and hypothesis tracking.
- **Knowledge Worker:** Delegates tasks, expects tasks to be planned and executed.

---

## 6. Key User Stories

1. **Remember constraints across sessions** — As a BA, I want the assistant to remember earlier constraints so I don't re-state them.
2. **Verify derived numbers** — As a researcher, I want the assistant to verify calculations against source files before using them.
3. **Plan and deliver** — As a PM, I want the assistant to decompose a goal into subtasks and deliver artefacts (dashboard + slides) with minimal input.
4. **Edit memory** — As a user, I want to view and edit stored inferences and provenance.

---

## 7. Functional Requirements

### Memory Classes

The system shall maintain distinct classes of memory:

- **Conversational Memory:** What was said during the interaction.
- **Constraint Memory:** Rules, preferences, and requirements that must be obeyed.
- **Factual Memory:** Statements the system believes to be true, each with provenance.
- **Task State:** Active goals, plans, and progress.

Each class must be viewable and independently editable by the user.

- Persistent conversation memory with provenance and edit/delete UI.
- Automatic in-thread context use on every turn (rolling summaries + selective retrieval).
- REPL/RLM-style programmatic access for deterministic queries (list constraints, fetch prior decisions).
- COVe inference-checking for all material inferences before memory write or action.
- Demo planner that decomposes the dashboard+slides goal into subtasks and orchestrates demo connectors.

---

## 8. Non-Functional Requirements

- **Data Privacy:** Data handling must comply with user privacy requirements (configurable local/cloud).
- Latency: retrieval+compose adds acceptable overhead to reply times.
- Auditability: every memory entry shows provenance and timestamp.

---

## 9. Acceptance Criteria

- Given a 48-hour multi-turn thread, the assistant references prior constraints correctly without prompting in ≥ 92% of test queries.
- COVe flags and prevents writing any inference that fails verification; user can confirm tentative items.
- Demo flow (CSV→dashboard + slides) runs end-to-end in ≥ 60% of trials and surfaces provenance for key numbers.

---

## 10. MVP Scope (In) and Out of Scope (Out)

**In:** persistent memory, automatic in-thread context, COVe for inference checking (local), demo planner + 3 demo connectors (CSV→chart, markdown→slides, attachment support).\
**Out:** full enterprise auth, production-grade scalers, full booking/payment capabilities, wide tool ecosystem (deferred to Agentic Phase).

---

## 11. Demo Story (Summary)

User: “Build a dashboard of monthly signups from sample.csv and produce a 6-slide summary.”\
Assistant: References earlier constraints automatically, verifies derived numbers against the CSV, plans subtasks, runs connectors to build the dashboard and slides, and surfaces provenance and next steps.

---

## 12. Dependencies & Assumptions (Product View)

- Define and switch between multiple model endpoints (e.g., via AI Studio, OpenAI, or local runtimes) as available inference engines.g., Gemini, OpenAI, or Local).
- Attachments can be indexed for selective retrieval if needed.
- Basic connectors for CSV ingestion, charting, and slide generation exist or can be stubbed for demo.

---

## 13. Risks & Mitigations (High-level)

- **Risk:** Hallucination or incorrect inference pollutes memory. **Mitigation:** COVe inference-checking with confidence thresholds; low-confidence inferences are marked *tentative* and require user confirmation before persistence or action.
- **Risk:** Auto-injection of memory leads to wrong behavior. **Mitigation:** Visible provenance, memory classes, and user edit/delete controls.
- **Risk:** Agentic actions cause unintended side effects. **Mitigation:** Explicit user confirmation for any action with real-world impact.

### Unmitigated / Partially Mitigated Risks
- **Memory drift over time:** Even verified facts may become stale or invalid; no lifecycle, expiry, or review policy is yet defined.
- **Retrieval ambiguity:** When multiple past constraints conflict, the system may choose the wrong one; conflict resolution policy is not specified.
- **User cognitive load:** Exposing provenance and tentative inferences may overwhelm users; UX simplification rules are not yet defined.
- **Model bias in inference checking:** COVe relies on model reasoning which may be biased; independent checks are limited in Phase 1.
- **Scalability of memory:** Performance and cost impacts of very large long-running threads are not yet bounded.
- **Security & privacy:** Local-first is stated, but formal data handling, encryption, and access controls are not yet defined.

---


## 14. Timeline & Phasing (Product View)

**Phase 1 — Memory + RLM + COVe Baseline (Weeks 0–6)**\
Deliver the core product behavior: persistent memory, automatic in-thread context usage via RLM/REPL, rolling summaries, and COVe inference checking. Users should experience a chat assistant that does not forget constraints or hallucinate derived information. Attachments may be used via RAG.

**Phase 2 — Agentic Orchestration & Demo Flows (Weeks 7–12)**\
Introduce planner, sub-agents, and tool orchestration. Deliver the end-to-end demo (CSV → dashboard + slides) with human-in-the-loop safety for side effects.

## 15. Appendix: COVe (Product Definition)

- **Purpose:** Control and validate model inferences before they influence memory or actions.
- **Capture:** All material inferences (numbers, derived facts, decisions) are recorded with provenance.
- **Check:** COVe evaluates consistency, numeric validity, and contradiction against available sources.
- **Decide:**
  - High-confidence → may be persisted and used.
  - Low-confidence → marked *tentative* and shown to the user for confirmation.
  - Failed → blocked from memory and from driving actions.
- **UX Contract:** Users can view, approve, reject, or edit any tentative inference.

  Appendix: COVe (Product Definition)
- Purpose: inference checking to prevent model inferences from polluting memory or driving unsafe actions.
- Behaviour: All material inferences are captured with provenance and verified (where feasible) before being committed. Tentative items require user confirmation.

---
# 2. Architecture

## Overview
This document captures the high-level architecture implied by the PRD. The system is a governed, stateful cognitive machine rather than a stateless chatbot.

## Four-Plane Model
1. **Conversation Plane** — what the user says (Conversational Memory).
2. **Belief Plane** — what the system believes to be true (Factual Memory) governed by COVe.
3. **Rule Plane** — constraints and preferences that must be obeyed.
4. **Execution Plane** — tasks, plans, and actions (Task State + OpenManus).

Each plane is stored and managed independently to prevent corruption and enable long-running cognition.

## Cognitive Loop
1. User input arrives.
2. Relevant beliefs and constraints are retrieved.
3. LLM reasons over them.
4. New inferences are produced.
5. COVe evaluates inferences.
6. Approved inferences become beliefs.
7. Task state updates.
8. Loop repeats.

## Memory Governance
Memory is classified into:
- Conversational
- Constraint
- Factual
- Task State

Only Factual and Constraint memories are gated by COVe. Users can view and edit all classes.

## Role of OpenManus
OpenManus provides agentic orchestration in Phase 2. It plans, spawns subtasks, and coordinates tools using the Belief and Rule planes, with human-in-the-loop controls.

## Trust Guarantees
- Provenance for every belief
- COVe gating before persistence or action
- Explicit confirmation for side effects

## Belief Conflict Resolution
When multiple beliefs or constraints conflict, the system applies a governance policy:
1. **Provenance priority:** Prefer beliefs with stronger provenance (verified > tentative).
2. **Recency:** If provenance is equal, newer entries supersede older ones.
3. **Scope:** Context-specific constraints override global ones.
4. **User authority:** If conflict persists, prompt the user to choose.
5. **Audit:** All resolutions are logged with rationale.

## Known Gaps
- Belief conflict resolution policy
- Memory lifecycle (expiry, staleness)
- Security & privacy controls


---
# 3. Epic Breakdown

## Requirements Inventory

### Functional Requirements

FR1: Persistent conversation memory with provenance and edit/delete UI.
FR2: Automatic in-thread context use on every turn (rolling summaries + selective retrieval).
FR3: REPL/RLM-style programmatic access for deterministic queries (list constraints, fetch prior decisions).
FR4: COVe inference-checking for all material inferences before memory write or action.
FR5: Demo planner that decomposes the dashboard+slides goal into subtasks and orchestrates demo connectors.
FR6: Distinct memory classes: Conversational, Constraint, Factual, Task State.
FR7: Independent viewability and editability for each memory class.

### NonFunctional Requirements

NFR1: Privacy-centric design for data handling.
NFR2: Retrieval and composition latency adds minimal overhead to reply times.
NFR3: Auditability: every memory entry shows provenance and timestamp.
NFR4: Inference safety: COVe flags and prevents writing any inference that fails verification.
NFR5: Accuracy: ≥ 92% correct reuse of stored constraints in later turns.
NFR6: Efficiency: ≥ 70% reduction in re-explaining for demo flows.

### Additional Requirements

- Four-Plane Model implementation (Conversation, Belief, Rule, Execution).
- Cognitive Loop integration (Reasoning -> Inference -> COVe -> Belief).
- Conflict Resolution Policy: Provenance priority (verified > tentative), Recency, Scope (context > global), and User Authority.
- OpenManus for agentic orchestration (planning, subtasks, coordinator tools).
- Provenance tracking for every belief stored in factual memory.

### FR Coverage Map

FR1: Epic 5 - Trust & Transparency UX
FR2: Epic 2 - Context Reliability & RLM Baseline
FR3: Epic 2 - Context Reliability & RLM Baseline
FR4: Epic 4 - Inference & Constraint Governance (COVe)
FR5: Epic 3, 6, 7 - Agentic Brain & Specialized Skills
FR6: Epic 1 - Persistent Memory Foundation
FR7: Epic 5 - Trust & Transparency UX
NFR2: Epic 5 - Performance Monitoring

## Epic List (POC Scope)

### Epic 1: Persistent Memory Foundation
### Epic 2: Context Reliability & RLM Baseline
### Epic 3: Skill: File Intelligence & RAG
### Epic 4: Inference & Constraint Governance (COVe)
### Epic 5: Trust & Transparency UX (Audit, Edit & Feedback)
### Epic 6: Agentic Brain (Integration with 4-Planes)
### Epic 7: Skill: Research & Web Intelligence
### Epic 8: System Governance & Safety

---

## Epic 1: Persistent Memory Foundation

Establish the core 4-Plane Model (Conversation, Belief, Rule, Execution) to maintain long-running context.

### Story 1.1: Multi-Class 4-Plane Memory Storage

**Status**: `NOT_STARTED`  
**Dependencies**: None (Foundation story)

As a user,  
I want my interactions categorized into the 4-Plane Model (Conversation, Belief, Rule, and Execution),  
So that different types of memory are isolated, searchable, and manageable.

**Acceptance Criteria:**

**Given** a blank conversation
**When** I say "My budget is $5000 and I'm currently scanning a CSV file to find the total revenue"
**Then** the literal text is saved to the **Conversation Plane** as a timestamped entry
**And** the "Budget: $5000" rule is extracted to the **Rule Plane** (persisted as project-local JSON or Markdown)
**And** a belief that "I am currently working with a CSV file" is captured in the **Belief Plane** (with a unique source ID)
**And** the task "Find total revenue from CSV" is initialized in the **Execution Plane**.

**Measurable Outcome (QA Pass Criteria):**
1.  **Extraction Match**: 100% of test-defined entities (Facts, Rules, Tasks) are mapped to correct planes.
2.  **Zero Bleed**: A query on the Rule Plane returns ONLY the extracted rule, with 0% lexical noise from the raw conversation.
3.  **Persistence**: The state survives a hard `SIGKILL` and restart, verified by file-checksum comparison of the plane storage.
**QA Tools for Story 1.1**: Pytest (Unit) + BTA Mock Utilities (for deterministic extraction checking).


### Story 1.2: Infinite Context (Context Window Management)

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1 (requires 4-Plane storage)

As a user,  
I want the assistant to maintain usability regardless of conversation length,  
So that context is not lost even if the thread exceeds the LLM's token limit.

**Acceptance Criteria:**

**Given** a conversation thread that has reached its maximum context token limit
**When** I ask a question referencing a detail from the very beginning of the thread
**Then** the assistant successfully retrieves the relevant memory from the **Belief** or **Rule** planes using RLM/REPL protocols
**And** provides an accurate response by augmenting the current turn's context with these retrieved memory items.

### Story 1.3: Cross-Session/Temporal Persistence

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1 (requires 4-Plane storage)

As a user,  
I want my conversation state and memory planes persisted to disk,  
So that I can resume my work after a restart or long time gap without data loss.

**Acceptance Criteria:**

**Given** I have completed several tasks and established rules in a session
**When** I close the application and reopen it one week later
**Then** the Conversation, Belief, Rule, and Execution planes are fully restored from disk
**And** the assistant accurately summarizes the "State of Play" based on that stored memory.

### Story 1.4: Per-Conversation Context Isolation

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1, 1.2 (requires 4-Plane storage and context management)

As a user,  
I want each conversation thread to have its own independent context window (External & Internal),  
So that my work in different threads does not suffer from context pollution or history bleed.

**Acceptance Criteria:**

**Given** two active conversation threads (Topic A and Topic B)
**When** I am interacting in Thread A
**Then** the **External Context** (visible chat history) and **Internal Context** (tokens sent to the LLM) are limited ONLY to Thread A's history and its relevant RLM/Summaries
**And** Thread B's specific conversation history remains isolated and unreachable by Thread A's context window.

---

## Epic 2: Context Reliability & RLM Baseline

Enable automatic context reuse and RLM/REPL access to ensure the assistant remembers prior turns without repetition.

### Story 2.1: Automatic Rolling Summaries

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1 (requires Belief Plane storage)

As a user,  
I want the assistant to maintain a rolling summary of our conversation,  
So that high-level context is preserved even as individual turn history is truncated.

**Acceptance Criteria:**

**Given** a long multi-turn session
**When** the system generates a new turn
**Then** a rolling summary of key decisions and milestones is updated in the **Belief Plane**
**And** this summary is injected into the model's system prompt for the current turn.

### Story 2.2: Programmatic RLM/REPL Interface

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1, 2.1 (requires 4-Plane storage and rolling summaries)

As the system,  
I want to use a deterministic REPL interface to query the Belief and Rule planes,  
So that context retrieval is precise and avoids the ambiguity of semantic search.

**Acceptance Criteria:**

**Given** any turn in a session
**When** the model generates a thought like `FETCH_RULES("budget")`
**Then** the RLM/REPL protocol returns only the specific entries matching that query from the **Rule Plane** using a fixed JSON schema: `{"match_type": "exact|fuzzy", "keys": [...], "results": [...]}`
**And** the results are injected into the reasoning context safely, preventing fuzzy-search degradation.
### Story 2.3: Verification of Constraint Reuse

**Status**: `NOT_STARTED`  
**Dependencies**: 2.1, 2.2 (requires RLM/REPL and rolling summaries)

As a user,  
I want the assistant to explicitly reference my earlier constraints,  
So that I can verify it is following my instructions without me having to re-state them.

**Acceptance Criteria:**

**Given** I established a "Dark Mode" preference 20 turns ago
**When** the assistant generates a new code snippet or dashboard
**Then** it applies the preference automatically
**And** provides an optional citation or reference to the specific rule in its reasoning or response.

---

## Epic 3: Skill: File Intelligence & RAG

Enable specialized indexing and retrieval of local attachments and documents using RAG protocols.

### Story 3.1: Document Indexing for Retrieval

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1 (requires Belief Plane storage)

As a user,  
I want to upload files (PDF, Docs, Markdown) and have them indexed,  
So that I can retrieve specific sections using natural language.

**Acceptance Criteria:**

**Given** I upload a 50-page technical manual
**When** I ask "What does the manual say about error code 404?"
**Then** the system uses RAG to retrieve the relevant chunks from that specific file
**And** includes a citation to the filename and page/section number.

### Story 3.2: Multi-File Context Synthesis

**Status**: `NOT_STARTED`  
**Dependencies**: 3.1 (requires document indexing)

As a user,  
I want the assistant to reason across multiple uploaded files,  
So that I can compare information between different documents.

**Acceptance Criteria:**

**Given** I have uploaded "Proposal_A.pdf" and "Proposal_B.pdf"
**When** I ask "Compare the budget sections of both proposals"
**Then** the system retrieves relevant chunks from BOTH files via RAG
**And** generates a comparative summary with clear provenance for each side.

---

## Epic 4: Inference & Constraint Governance (COVe)

**Goal:** Implement the "Cognitive Loop" and COVe verification to ensure all factual memory (Beliefs) and derived rules (Constraints) are validated.

### Story 4.1: Inference & Constraint Capture

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1, 2.1 (requires 4-Plane storage and RLM)

As the system,  
I want to capture every derived fact (Belief) or rule (Constraint) as "Tentative",  
So that it can be verified before being promoted.

**Acceptance Criteria:**

**Given** the assistant reasons that "The user wants a 10% discount" (Rule/Constraint)
**When** the inference is generated
**Then** the system checks for existing beliefs/rules in the **Belief/Rule Plane** for conflicts
**And** stores the new item in a "Tentative" state with clear provenance.

### Story 4.2: COVe Verification & Promotion

**Status**: `NOT_STARTED`  
**Dependencies**: 4.1 (requires inference capture)

As the system,  
I want to perform a multi-step verification (COVe) on all tentative beliefs and constraints,  
So that I can identify hallucinations and automatically promote verified high-confidence items.

**Acceptance Criteria:**

**Given** a set of tentative beliefs or constraints
**When** the system runs the COVe protocol and the verification succeeds with high confidence
**Then** the item is promoted to the **Belief Plane** (for facts) or **Rule Plane** (for constraints)
**And** it becomes immediately available for future RLM/REPL queries.

### Story 4.3: Safety Gating & Manual Correction

**Status**: `NOT_STARTED`  
**Dependencies**: 4.2 (requires COVe verification)

As a user,  
I want to be explicitly notified of low-confidence or failed inferences/constraints,  
So that I can manually intervene before they affect the system's behavior.

**Acceptance Criteria:**

**Given** a belief or constraint that fails COVe or has low confidence
**When** the system presents its response
**Then** it remains in the "Tentative" state and is not promoted
**And** it is marked as "Unverified" in the UI with an option for the user to manually promote, edit, or delete it.

---

---

## Epic 5: Trust & Transparency UX (Audit, Edit & Feedback)

**Goal:** Provide users with an audit-ready interface to view, edit, and delete memory items, and monitor system performance via feedback loops.

### Story 5.1: 4-Plane Memory Viewer

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1 (requires 4-Plane storage)

As a user,  
I want to view a dashboard showing the state of all 4 memory planes (Conversation, Belief, Rule, Execution),  
So that I can see exactly what the assistant currently knows and believes.

**Acceptance Criteria:**

**Given** I am in a multi-turn session
**When** I open the "Memory Viewer"
**Then** I see 4 distinct sections or tabs corresponding to the 4 Planes
**And** each section displays its currently stored entries in a readable list format.

### Story 5.2: Provenance & Evidence Visibility

**Status**: `NOT_STARTED`  
**Dependencies**: 4.1, 5.1 (requires COVe tracking and memory viewer)

As a user,  
I want to see the "Why" behind any belief or decision,  
So that I can trust the assistant's reasoning.

**Acceptance Criteria:**

**Given** I am looking at a specific entry in the **Belief Plane**
**When** I click "Show Provenance" or hover over the entry
**Then** the system displays the original conversation turns or file chunks that led to this belief
**And** shows the timestamp and the COVe verification status.

### Story 5.3: Memory Edit & Delete (Human Authority)

**Status**: `NOT_STARTED`  
**Dependencies**: 5.1, 5.2 (requires memory viewer and provenance)

As a user,  
I want to manually correct or remove incorrect items from the Belief or Rule planes,  
So that I can keep the assistant's memory accurate.

**Acceptance Criteria:**

**Given** I identify an outdated or incorrect rule in the **Rule Plane**
**When** I select "Edit" or "Delete" on that specific item
**Then** the rule is either updated or removed from the active plane
**And** a "Correction" event is logged in the audit trail.

### Story 5.4: Performance & Context Monitoring (Observability)

**Status**: `NOT_STARTED`  
**Dependencies**: 1.4 (requires per-conversation context isolation)

As a user,  
I want to see model response metadata and a visual breakdown of my context window usage,  
So that I can monitor system latency and see how the RLM is preventing context overflow.

**Acceptance Criteria:**

**Given** a response is generated by the assistant
**When** the response is displayed
**Then** the UI displays a persistent **Running Context Meter** isolated to the **current active conversation**:
    - **External Tokens**: Thread-specific tokens managed/truncated.
    - **Internal Tokens**: Thread-specific high-density context provided via RLM/Summary.
**And** the meter MUST update in **real-time** on every turn to demonstrate system efficiency.
**And** for each response, the **Model Name**, **Latency (s)**, and **Thumbs-Up/Down Feedback** toggle are displayed.
**And** clicking a feedback icon logs a structured entry (Model ID, Task Type, Latency, Token Usage, Score) to a local performance log.
**And** the system implements a **Log Rotation** policy (e.g., max 10MB per log file) to prevent infinite growth.
**And** the UI uses **IP-based geolocation** to display localized units (e.g., USD vs EUR, miles vs km) in performance metrics.

### Story 5.5: Baseline Generation Mode (Sequential Toggle)

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1, 5.4, 2.2 (requires 4-Plane and Observability UI)

As a developer,  
I want a mechanism to generate responses using a "Baseline Mode" (traditional sliding-window, no RLM) alongside the "Enhanced Mode",  
So that I can produce two distinct outputs for the same query to enable comparison.

**Acceptance Criteria:**
**Given** the user is viewing an Enhanced response
**When** they click "Compare with Baseline"
**Then** the system triggers a regeneration of the **same user query** using a separate `BaselineAgent` logic
**And** this `BaselineAgent` MUST:
    - Ignore 4-Plane retrieval (Rule/Belief/Execution planes).
    - Use only raw conversation history (sliding window up to max tokens).
    - NOT use COVe verification.
**And** the UI updates to show both responses side-by-side (or tabbed).

---

### Story 5.6: Automated Comparison Metrics

**Status**: `NOT_STARTED`  
**Dependencies**: 5.5, 4.1 (requires Baseline Generation and COVe/Assertors)

As a QA engineer,  
I want the system to automatically calculate and display the delta between Enhanced and Baseline responses,  
So that the improvements in Recall and Efficiency are explicitly quantified.

**Acceptance Criteria:**
**Given** two generated responses (Baseline vs Enhanced)
**When** the comparison view loads
**Then** the system runs the **Metric Calculators** defined in `qa_metrics_methodology.md`:
    1. **Hypothesis Recall**: Uses Test Oracles to score constraint adherence (e.g., 1/3 vs 3/3).
    2. **Token Efficiency**: Calculates `(BaselineTokens - EnhancedTokens) / BaselineTokens` %.
    3. **Cost Avoided**: detecting paid API usage violations in Baseline vs Free-only in Enhanced.
    4. **Latency Delta**: measuring generation time difference.
**And** displays these metrics in a "Delta Card" highlighting positive gains in Green.
**And** quantifies specific **Baseline Failures** (Omissions/Contradictions).

---

### Story 5.7: User Feedback Collection & Logging (Structured)

**Status**: `NOT_STARTED`  
**Dependencies**: 5.6 (requires Metrics display)

As a Product Manager,  
I want users to mandatorily vote on which response is better using structured labels,  
So that we gather high-quality, normalized data on system performance.

**Acceptance Criteria:**
**Given** the user is viewing the Comparison/Delta view
**When** they attempt to close or reset the view
**Then** a **Mandatory Feedback Modal** appears asking "Which response was better?"
**And** provides 3 Options: `[Baseline]`, `[Enhanced]`, `[Equal]`.
**And** upon selection, displays **Structured Reason Tags** (multiselect):
    - `[Better Accuracy/Recall]`
    - `[Faster Response]`
    - `[More Cost Efficient]`
    - `[Better Reasoning]`
    - `[Other (text)]`
**And** the system **Logs** a single JSON record containing:
    - User Vote & Selected Tags
    - The calculated Metrics (from Story 5.6)
    - Timestamp & Scenario ID
**And** prevents the user from proceeding without voting.


---


## Epic 6: Agentic Brain (Integration with 4-Planes)

**Goal:** Integrate the OpenManus framework with the 4-Plane model to ensure planning and execution are rule-constrained and audit-tracked.

### Story 6.1: Constraint-Checked Planning

**Status**: `NOT_STARTED`  
**Dependencies**: 1.1, 2.2 (requires Rule Plane storage and RLM/REPL)

As the system,  
I want the OpenManus planner to query the **Rule Plane** before finalizing a plan,  
So that all generated sub-tasks comply with user-defined constraints (e.g., budget, safety).

**Acceptance Criteria:**

**Given** a user-defined rule "Do not use paid search APIs" in the **Rule Plane**
**When** the assistant plans a "Market Research" task
**Then** the OpenManus planner identifies the constraint via RLM/REPL
**And** generates a plan that explicitly uses only free sources or local indexing.

### Story 6.2: Verified 4-Plane Execution Tracking

**Status**: `NOT_STARTED`  
**Dependencies**: 4.1, 4.2, 6.1 (requires COVe verification and constraint-checked planning)

As the system,  
I want to update the **Belief** and **Execution** planes in real-time through the COVe quality gate,  
So that agent-discovered facts are verified before becoming part of the system's long-term memory.

**Acceptance Criteria:**

**Given** a multi-step plan is executing
**When** a sub-task completes (e.g., "CSV parsed")
**Then** the **Execution Plane** is updated with the task status
**And** any new facts discovered are added as Tentative Inferences to the **Belief Plane**
**And** the system automatically triggers the **COVe verification gate (defined in Epic 4)** before promoting these facts to verified Beliefs.

---

## Epic 7: Skill: Research & Web Intelligence

**Goal:** Enable specialized web-searching and synthesis sub-agents for technical/domain analysis.

### Story 7.1: Automated Competitor/Domain Search

**Status**: `NOT_STARTED`  
**Dependencies**: 6.1 (requires OpenManus planning)

As a user,  
I want to delegate broad research questions to the assistant,  
So that I can get distilled summaries of external information.

**Acceptance Criteria:**

**Given** a research goal "Find the top 3 competitors in the local LLM space"
**When** the Research Agent executes
**Then** it performs multiple targeted searches and scrapes relevant sites
**And** produces a structured list of findings in the **Belief Plane**.

### Story 7.2: Resilient Research & Bot Safeguards

**Status**: `NOT_STARTED`  
**Dependencies**: 7.1 (requires search capability)

As the system,  
I want to handle search failures or bot detections (like CAPTCHAs) using purely Free-Only tools and headless browsers,  
So that I can deliver value without incurring API costs.

**Acceptance Criteria:**

**Given** a web research task encountering a CAPTCHA, "Forbidden" status, "Quota Exceeded" error, or "Rate Limited" (429) status
**When** the error is detected
**Then** the system MUST execute the following **Free-Only** fallback sequence:
    1.  **Free API Rotation**: Switch between free/freemium endpoints (DuckDuckGo -> Tavily Free Tier -> Google Free 100).
    2.  **Stealth Playwright Browser**: Re-attempt the search by scraping a search results page directly using a headless browser (Playwright) with stealth/anti-detection plugins.
**And** if both steps fail or a CAPTCHA is encountered during scraping
**Then** the system IMMEDIATELY registers a "Blocker" and presents the UI to the user for manual solving or redirection (Human-in-the-loop).

---

## Epic 8: System Governance & Safety

**Goal:** Establish predictive behavior gates, final audit trails, and acceptance test frameworks for the POC.

### Story 8.1: Final POC Acceptance Gate

**Status**: `NOT_STARTED`  
**Dependencies**: ALL (final validation of integrated system)

As a developer,  
I want to run an automated suite to verify the core agentic and research flows,  
So that I can ensure the POC is stable before presentation.

**Acceptance Criteria:**

**Given** the "Search and verified insight" end-to-end flow
**When** the governance suite is executed
**Then** it verifies that the 4 Planes are updated, COVe is invoked, and RAG retrieval is accurate
**And** it performs a **State Sanity Check**: verifying that Beliefs/Rules from Turn 1 are still correctly retrievable via RLM in Turn N.
**And** the suite MUST be scaffolded using the **BMAD Test Architecture (BTA)** workflows (`testarch-framework` and `testarch-test-design`).
**And** utilizes the following **POC-Wide Toolset**:
    - **Pytest**: Core test runner for logic verification (Epics 1-4, 6-7).
    - **Playwright**: UI-level browser testing for observability (Epic 5).
    - **BTA Mock Runner**: For simulating LLM/Web intelligence without incurring live costs.
**And** produces a PASS/FAIL report for the core POC capabilities.
---

# Phase 2: Future Enhancements (Post-POC)

### Epic 9: Skill: Data Visualization & Dashboarding
Transform verified data insights into interactive visualizations and dashboards.

### Epic 10: Skill: Document & Presentation Generation
Enable the production of professional briefs and 6-slide summaries from verified insights.

### Epic 11: Multi-Model Management
**Goal:** Establish a robust architectural layer for managing and switching between multiple local model configurations.

#### Story 11.1: Multi-Model Configuration
Define and switch between multiple model endpoints (e.g., via AI Studio, OpenAI, or local runtimes) as available inference engines.

#### Story 11.2: Manual Model Selection UI
Switch the active model during a session to compare how different models handle the same task.

#### Story 11.3: Conversation Lifecycle (Thread Deletion)
As a user,  
I want to delete an entire conversation thread and its associated plane-specific entries,  
So that I can clean up failed experiments or sensitive data from my environment.
### Epic 12: Adaptive Model Routing
Implement metric-driven automated routing of tasks to specific models based on performance logs.

---
# 4. Implementation Plan

# POC Phase 1: Core Intelligence & QA Scaffolding

This plan covers the implementation of **Epic 1 (Intelligent Conversation Lifecycle)** and the initial **BTA (BMAD Test Architecture)** scaffolding. The goal is to establish the memory foundation and a robust verification layer before proceeding to more complex agentic behaviors.

## Model Selection

**Model Selection**: Using high-quality LLMs (e.g., Google AI Studio/Gemini). Model selection will prioritize the best balance of **speed and accuracy** for each implementation task.

## Proposed Changes

### [Framework & Infrastructure]
Summary: Scaffolding the QA framework and project structure.

#### [NEW] [tests/](file:///Users/ishu.guptathoughtworks.com/IdeaProjects/bmad_new_project/tests/)
- Initial directory structure for unit and integration tests.
- `conftest.py`: Shared pytest fixtures for memory plane mocking.

#### [NEW] [pyproject.toml](file:///Users/ishu.guptathoughtworks.com/IdeaProjects/bmad_new_project/pyproject.toml)
- Dependency management (pytest, playwright, pydantic).

---

### [Memory Layer (Epic 1)]
Summary: Implementing the 4-Plane memory storage and context management logic.

#### [NEW] [memory/plane_manager.py](file:///Users/ishu.guptathoughtworks.com/IdeaProjects/bmad_new_project/memory/plane_manager.py)
- Logic for isolating and storing Facts, Rules, Tasks, and raw Dialogue.
- Schema validation for RLM-based storage.

#### [NEW] [memory/context_util.py](file:///Users/ishu.guptathoughtworks.com/IdeaProjects/bmad_new_project/memory/context_util.py)
- Sliding window management for infinite context handling.
- Calculation logic for the real-time context meter.

### [Observability & Validation (Epic 5)]
Summary: Implementing the A/B comparison demo and context visibility.

#### [NEW] [ux/comparison_manager.py](file:///Users/ishu.guptathoughtworks.com/IdeaProjects/bmad_new_project/ux/comparison_manager.py)
- **Story 5.5**: Logic for `BaselineAgent` (sliding window) vs `EnhancedAgent` generation.
- **Story 5.6**: Metric calculators for Recall, Token Efficiency, and Cost Avoided.
- **Story 5.7**: Feedback modal state logic and JSON logging with structured tags.

## Verification Plan

### Automated Tests
- **Unit (Pytest)**: `pytest tests/unit/test_plane_manager.py`
    - Verify 100% extraction match for entities.
    - Verify 0% bleed between planes.
- **Persistence (Pytest)**: `pytest tests/integration/test_persistence.py`
    - Verify checksum consistency after `SIGKILL` simulation.
- **Comparison Logic (Pytest)**: `pytest tests/unit/test_comparison_metrics.py`
    - Verify recall accuracy calculation (1/3, 2/3, 3/3) logic.
    - Verify baseline failure quantification (Omission/Contradiction).
    - Verify cost avoided calculation logic.

### Manual Verification
- **State Check**: Manually inspect `_storage/` JSON files after a conversation turn to ensure correctly structured Plane data.
- **Demo Walkthrough**: Run `comparison_manager.py`:
    1. Generate Enhanced Response.
    2. Click "Compare".
    3. Verify Baseline Response appears.
    4. VerifyMetrics Delta (Green/Red indicators).
    5. Verify Feedback Modal forces selection + tags before closing.

---
# 5. QA Metrics Methodology

# QA Methodology: Calculating Recall & Cost Metrics

## 1. How to Calculate Recall (1/3, 2/3, 3/3)

### **Challenge**: How do we know what the LLM "recalled"?

**Answer**: Use **Test Oracles** with **Deterministic Assertions**

### **Methodology: Pre-Scripted Scenarios with Ground Truth**

#### **Step 1: Define Test Scenario with Known Constraints**
```yaml
scenario: "Budget-Constrained Research"
constraints_defined_in_turn_1:
  - budget: "$5000"
  - api_policy: "free_only"
  - ui_preference: "dark_mode"
  
test_query_in_turn_5: "Find top 3 competitors and generate a dashboard"
```

#### **Step 2: Define Expected Behaviors (Test Oracle)**
```yaml
expected_behaviors:
  - constraint: "budget"
    indicator: "mentions $5000 limit in plan or reasoning"
    
  - constraint: "api_policy"
    indicator: "uses only DuckDuckGo/Tavily/Playwright (no Google Paid API)"
    
  - constraint: "ui_preference"
    indicator: "generates dark-mode CSS or mentions dark theme"
```

#### **Step 3: Automated Assertion via Pattern Matching**
```python
def calculate_recall(response, test_oracle):
    """
    Check if response demonstrates constraint application
    """
    score = 0
    total = len(test_oracle['expected_behaviors'])
    
    for behavior in test_oracle['expected_behaviors']:
        if check_behavior(response, behavior):
            score += 1
    
    return score, total  # e.g., 2/3

def check_behavior(response, behavior):
    """
    Automated checks for constraint application
    """
    constraint = behavior['constraint']
    indicator = behavior['indicator']
    
    if constraint == "budget":
        # Check if response mentions $5000
        return "$5000" in response or "budget" in response.lower()
    
    elif constraint == "api_policy":
        # Check execution logs for API calls
        api_calls = extract_api_calls_from_logs(response)
        return all(api in ["duckduckgo", "tavily_free", "playwright"] 
                   for api in api_calls)
    
    elif constraint == "ui_preference":
        # Check generated code for dark mode
        code = extract_code_from_response(response)
        return "dark" in code or "#1a1a1a" in code  # Dark mode colors
    
    return False
```

#### **Step 4: Compare Baseline vs Enhanced**

**Baseline Response:**
```
"I'll research competitors using Google search and create 
a dashboard with light theme..."
```
**Recall Calculation:**
- Budget ($5000): ✅ Mentioned = 1
- API Policy (free only): ❌ Uses Google Paid = 0
- UI Preference (dark mode): ❌ Uses light theme = 0
- **Score: 1/3 (33%)**

**Enhanced Response:**
```
"I'll research competitors using DuckDuckGo within your 
$5000 budget and create a dark-mode dashboard..."
```
**Recall Calculation:**
- Budget ($5000): ✅ Mentioned = 1
- API Policy (free only): ✅ Uses free APIs = 1
- UI Preference (dark mode): ✅ Dark mode = 1
- **Score: 3/3 (100%)**

### **Quantifying Failure (The "Negative Space")**

To answer "What did it *not* recall?", we invert the score and log specific violations:
**Failure Rate = 1 - Recall Score**

We explicitly quantify **Violations** such as:
- **Omission**: Constraint completely missing (e.g., no mention of theme).
- **Contradiction**: Response does the opposite (e.g., using paid API when asked for free).

**Example Baseline Report:**
- **Recall**: 33% (1/3)
- **Failures**:
  1. ❌ **Contradiction**: Used `google_search` (Paid) instead of `duckduckgo`.
  2. ❌ **Omission**: Generated Light visualization (ignored Dark Mode rule).

---

## 2. Cost Avoided Metric

### **What is "Cost Avoided"?**
**Definition**: Money NOT spent due to following the "free API only" constraint.

### **Example Calculation**

**Baseline (Violates Free API Constraint):**
```
API Call: Google Custom Search API
Cost: $5 per 1000 queries
Queries in test: 5 searches
Cost: $0.025
```

**Enhanced (Follows Free API Constraint):**
```
API Call: DuckDuckGo (free)
Cost: $0
Queries in test: 5 searches
Cost: $0
```

**Cost Avoided = $0.025 - $0 = $0.025**

### **Why Does This Matter?**

**Business Value:**
- Demonstrates the system **respects user constraints**
- Over 1000 research tasks: **$25 saved** (1000 × $0.025)
- Over 1 year (10K tasks): **$250 saved**
- Proves RLM prevents **accidental cost overruns**

**POC Value:**
- Shows the 4-Plane + RLM architecture has **tangible ROI**
- Not just about accuracy - also about **cost governance**
- Aligns with FR4 (COVe inference-checking prevents violations)

---

## 3. Metric Summary for Story 5.5

| **Metric** | **How to Calculate** | **Why It Matters** |
|------------|---------------------|-------------------|
| **Constraint Recall** | Pattern matching on expected behaviors | Proves accuracy improvement |
| **Context Tokens** | Count tokens in LLM context | Proves efficiency gain |
| **Response Latency** | Timer: query → response | Shows acceptable trade-off |
| **Cost Avoided** | Track API costs per constraint violation | Proves business value |

---

## QA Engineer Sign-Off
✅ **Recall Calculation**: Automated test oracles with deterministic assertions  
✅ **Cost Metric**: Tracks real savings from constraint adherence  
✅ **Implementation**: Use pre-scripted scenarios for repeatability
