# Story 7.3: Deep Content Distillation & Conflict Resolution (The Vincent Path)

**Status**: `READY_FOR_DEV`  
**Epic**: 7 (Research & Web Intelligence)  
**Dependencies**: 7.1, 7.2

## User Narrative
As a **Knowledge Worker**,  
I want the agent to read full web pages and distill atomic facts into my Rule and Belief planes,  
So that I can get accurate, grounded answers that resolve contradictions between different sources.

## Acceptance Criteria
1.  **Stage E (Deep Extraction)**: Given a list of URLs from a search, the system must fetch the full markdown content for the top-ranked results (Utility RAG).
2.  **Stage D (Atomic Distillation)**: The system must extract `{"entity": "...", "value": "...", "source": "..."}` objects from the deep content using a small-chunk (1500 tokens) distillation pattern to ensure local LLM stability.
3.  **Stage R (Conflict Resolution)**: When multiple sources provide different values for the same entity (e.g., price or location), the system must flag these as conflicts in the registry.
4.  **Stage S (Synthesis)**: The final response must explicitly cite the sources for every claim and provide a "Neutral Arbiter" synthesis for any detected conflicts.
5.  **Grounding**: The system must NOT hallucinate missing data; if a property (e.g., price) is not in the text, it must report "Not found in source".

## [DEV] Tech Tasks
- [ ] Implement `IntelligenceManager` to orchestrate Stage E, D, R, and S.
- [ ] Implement `TavilyExtractProvider` in `tools/extraction_provider.py`.
- [ ] Extend `ManusAgent` logic to call `IntelligenceManager` when `intent == RESEARCH`.
- [ ] Integrate conflict-tagging logic in `MemoryEngine` or specialized `Arbiter` module.
- [ ] Add `[View Trace]` support for the 4-stage extraction pipeline in the UI (Server integration).

## [QA] Test Scenarios
*(To be populated by QA / Test Architect workflow)*
> [!NOTE]
> Placeholder for automated and manual verification scenarios.
