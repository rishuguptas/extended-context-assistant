# Brainstorm — Persistent, Goal-Directed Local Assistant

## Problem
Modern chat assistants lose context and constraints over long, multi-turn work. Professionals (BAs, PMs, researchers) need persistent, trustworthy conversations that do not require repetition and do not hallucinate their own inferences.

## Vision
A local-first assistant that behaves like a long-term cognitive partner: it remembers, verifies what it believes, and (later) can act through tools safely.

## Core Ideas
- **Persistent Memory** outside the LLM to avoid token limits.
- **RLM/REPL** so the model can programmatically access and operate on large context.
- **COVe (Inference Checking)** to prevent hallucinated or incorrect beliefs from polluting memory or driving actions.
- **OpenManus (Agentic Orchestration)** as a separate phase for planning, delegation, and execution.
- **RAG only for attachments/external docs**, not for in-thread memory.

## Phases
**Phase 1 — Memory + RLM + COVe**  
Deliver automatic in-thread context, belief governance, provenance, and trust UX.

**Phase 2 — Agentic Orchestration**  
Add planning, sub-agents, and tool coordination (research, data, documents, etc.).

## Target Users
- Business Analysts
- Product Managers
- Research Analysts
- Knowledge Workers

## Demo Anchor
CSV → metrics → charts → slides, showing memory reuse, COVe-verified numbers, and (in Phase 2) orchestrated execution.

## Risks
- Wrong memories are worse than no memory.
- Users must see and control what the system believes.
- Autonomy must come only after trust.

