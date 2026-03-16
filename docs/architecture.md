# Architecture — Persistent, Goal-Directed Local Assistant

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

## Technical Stack
- **Cognitive Core**: `ManusAgent` (ReAct Loop)
- **Memory Engine**: `PlaneManager` (4-Plane Architecture)
- **LLM Backend**: Ollama (supports `llama3.1`, `mistral`) or Cloud Provider
- **Context Strategy**: Hybrid RLM
    - **Structured**: 4-Plane Injection (Rules/Beliefs)
    - **Unstructured**: MapReduce via `history` variable (Full Conversation Audit)

## Role of OpenManus
OpenManus provides agentic orchestration in Phase 2. It plans, spawns subtasks, and coordinates tools using the Belief and Rule planes, with human-in-the-loop controls.

## Trust Guarantees
- **Provenance**: Every belief links to a source message or tool result.
- **COVe**: "Chain of Verification" auditing before persistence.
- **Explicit Confirmation**: For side effects (file writes, execution).

## Belief Conflict Resolution
When multiple beliefs or constraints conflict, the system applies a governance policy:
1. **Provenance priority:** Prefer beliefs with stronger provenance (verified > tentative).
2. **Recency:** If provenance is equal, newer entries supersede older ones.
3. **Scope:** Context-specific constraints override global ones.
4. **User authority:** If conflict persists, prompt the user to choose.
5. **Audit:** All resolutions are logged with rationale.

## RLM Implementation Pattern (Adopted Jan 2026)
The system follows the **Recursive Language Modeling (RLM)** pattern for infinite context:
1.  **Variable Injection**: The full conversation history is exposed to the Agent as a REPL variable (`history`).
2.  **Programmatic Scanning**: The Agent writes Python code to scan, filter, and summarize this history ("MapReduce").
3.  **Context Window**: Kept lean. Only active Rules, Beliefs, and the immediate buffer are injected directly. Deep history is accessed via code.

## Known Gaps
- **Belief Consoldiation**: "Compaction" workflow for conflicting beliefs (Party Mode design pending).
- **Memory Lifecycle**: Expiry of old/stale beliefs.

