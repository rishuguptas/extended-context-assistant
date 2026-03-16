# Definition of Done (DoD)

A story is considered **DONE** only when all the following criteria are met:

### 1. Functional Verification
- [ ] All **Acceptance Criteria (AC)** defined in the story are passed.
- [ ] No regressions are introduced to previously completed stories.

### 2. Quality Assurance
- [ ] All **Measurable Outcomes** (QA Pass Criteria) are verified.
- [ ] Automated tests (Pytest/Playwright) are implemented and passing.
- [ ] Mock-based testing (BTA Mock Runner) covers edge cases.

### 3. Engineering Excellence
- [ ] Code follows project patterns (Isolation, 4-Plane model, Cognition Loop).
- [ ] Minimal token overhead (as per NFR2).
- [ ] Proper provenance tracking for all stored beliefs/rules.

### 4. Documentation & Status
- [ ] Story status is updated to `DONE` in `epics.md`.
- [ ] Relevant implementation details are captured in the project logs.
- [ ] User is notified of the completed feature via `walkthrough.md`.

### 5. Dependency Impact Validation
- [ ] All dependent stories have been reviewed for breaking changes.
- [ ] If upstream changes occurred, dependent stories' AC are updated accordingly.
- [ ] Dependency graph in `epics.md` remains accurate.
