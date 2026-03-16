# PRD: Persistent, Goal-Directed Local Assistant (POC)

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

- **Data Privacy:** All data processing and storage must remain 100% local (offline-capable).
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

- Define and switch between multiple local model endpoints (e.g., Llama 3, Mistral) via Ollama.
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

# End of document

