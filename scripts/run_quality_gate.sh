#!/bin/bash
# BMAD Local Quality Gate
# Simulates the GitHub Actions CI pipeline locally.

set -e

echo "🧪 Running BMAD Quality Gate..."

# 1. Dependency Check
if ! command -v pytest &> /dev/null; then
    echo "❌ pytest not found. Please install requirements: pip install -e \".[dev]\""
    exit 1
fi

# 2. Run Comprehensive Test Suite
# Including all unit tests and core integration tests
python -m pytest \
    tests/unit/ \
    tests/integration/test_archive_retrieval.py \
    --cov=agents \
    --cov=memory \
    --cov=tools \
    --cov=server \
    --cov-report=term-missing \
    --cov-fail-under=50 \
    --junitxml=test-results/junit.xml

echo "✅ Quality Gate Passed! Coverage is above 50% and all core tests are green."
