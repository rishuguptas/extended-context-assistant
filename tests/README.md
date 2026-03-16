# Test Framework Architecture
**Test Architect: Murat (TEA)**  
**Date**: 2026-01-19

---

## Overview

This project uses a **dual test framework architecture** for comprehensive coverage:
1. **Python/pytest** for backend integration tests (semantic extraction, API endpoints)
2. **Playwright** for frontend E2E tests (web UI, user flows)

---

## 1. Backend Testing (Python/pytest)

### Setup

```bash
# Install test dependencies
pip install -r requirements-test.txt

# Run all tests
pytest

# Run with coverage
pytest --cov

# Run specific test categories
pytest -m integration  # Integration tests only
pytest -m unit         # Unit tests only
pytest -m semantic     # Semantic extraction tests
pytest -m api          # API endpoint tests
```

### Test Structure

```
tests/
├── conftest.py                          # Shared fixtures and configuration
├── integration/
│   ├── test_semantic_extraction_pipeline.py  # Core extraction logic
│   ├── test_api_endpoints.py                 # FastAPI endpoints
│   └── test_thread_isolation.py              # Thread isolation & persistence
└── unit/
    ├── test_memory_engine.py            # MemoryEngine unit tests
    └── test_compound_rule_parser.py     # Parser logic tests
```

### Key Test Fixtures

- `test_client`: FastAPI TestClient for API testing
- `llm_client`: Ollama client for semantic extraction
- `semantic_extractor`: SemanticExtractor instance
- `memory_engine`: MemoryEngine with isolated storage
- `sample_queries`: Collection of test queries by category

### Test Markers

- `@pytest.mark.integration`: Integration tests (API, extraction pipeline)
- `@pytest.mark.unit`: Unit tests (individual functions)
- `@pytest.mark.semantic`: Semantic extraction tests
- `@pytest.mark.api`: API endpoint tests
- `@pytest.mark.slow`: Slow tests (LLM calls, network)
- `@pytest.mark.llm_required`: Tests requiring Ollama

###Coverage Targets

- **Memory Engine**: 90%+ (core business logic)
- **Semantic Extractor**: 80%+ (LLM integration makes 100% impractical)
- **API Endpoints**: 95%+ (high-value integration points)
- **Overall Project**: 80%+

---

## 2. Frontend Testing (Playwright) - [TO BE IMPLEMENTED]

### Setup

```bash
# Install Playwright
npm init -y
npm install -D @playwright/test

# Install browsers
npx playwright install
```

### Test Structure (Planned)

```
tests/
├── e2e/
│   ├── chat-interface.spec.ts      # Chat UI flows
│   ├── sidebar-threads.spec.ts     # Thread management
│   └── memory-planes.spec.ts       # Memory CRUD operations
└── playwright.config.ts
```

### Coverage Areas (Planned)

- Chat interface (send message, receive response)
- Thread switching and persistence
- Memory plane UI (Rule, Belief, Execution, Conversation)
- Memory CRUD (edit, delete entries)

---

## Running Tests

### Quick Start

```bash
# Run all backend tests
pytest

# Run all backend tests with coverage
pytest --cov --cov-report=html

# Run only fast tests (exclude slow LLM tests)
pytest -m "not slow"

# Run smoke tests for CI
pytest -m smoke

# Run specific test file
pytest tests/integration/test_semantic_extraction_pipeline.py

# Run specific test
pytest tests/integration/test_semantic_extraction_pipeline.py::TestSemanticExtractionPipeline::test_manali_accommodation_query
```

### CI/CD Integration

```yaml
# .github/workflows/test.yml (example)
name: Tests

on: [push, pull_request]

jobs:
  backend-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.9'
      - run: pip install -r requirements.txt
      - run: pip install -r requirements-test.txt
      - run: pytest -m "not slow" --cov --junit-xml=test-results/junit.xml
      - uses: actions/upload-artifact@v3
        with:
          name: coverage-report
          path: test-results/
```

---

## Test Quality Standards

### Isolation
- Each test is independent (no shared state)
- Fixtures provide clean test data
- Auto-cleanup after each test

### Determinism
- No flaky tests tolerated
- Explicit waits, not time-based
- Mock external dependencies when needed

### Coverage
- Every user story has integration tests
- Critical paths have multiple test scenarios
- Edge cases explicitly covered

### Performance
- Fast tests run in <5s
- Slow tests marked with `@pytest.mark.slow`
- Parallel execution supported

---

## Knowledge Base References

**Test Architect (TEA) Knowledge Base:**
- `fixture-architecture.md` - Pure function → fixture composition pattern
- `data-factories.md` - Faker-based test data with auto-cleanup
- `test-quality.md` - Test design principles (deterministic, isolated, explicit)

---

## Next Steps

1. ✅ Python/pytest framework scaffolded
2. ✅ Integration tests for semantic extraction created
3. ✅ API endpoint tests created
4. ⏳ Add Playwright E2E tests for frontend
5. ⏳ Configure CI/CD pipeline
6. ⏳ Reach 80%+ test coverage

---

**Test Philosophy**: *"Tests first, AI implements suite validates."* - Murat (TEA)
