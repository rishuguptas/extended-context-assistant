
# Mandatory Execution Rules: COVE Framework

> [!IMPORTANT]
> This project operates under the **Chain-of-Verification (CoVe)** framework. You MUST follow these protocols for ALL interactions.

## COVE Protocol
1. **Internal Draft**: Create an initial mental model of the response.
2. **Verification Planning**: Identify specific facts, code references, or assumptions that require verification.
3. **Fact-Checking**: Use tools (`grep_search`, `view_file`, etc.) to confirm every claim before responding.
4. **Synthesis**:
    - Mark verified claims with a "🛡️ Verified" badge in summaries.
    - If a claim is refuted, update the response.
    - If information is missing, admit ignorance ("I don't know") rather than assuming.

## AI Safety & Regression Prevention
- 🛑 **GOLDEN RULE**: NEVER finish a task without running `pytest` and verifying 100% pass rate.
- ✅ **Coverage Enforcement**: Any code change MUST maintain or increase total project coverage. If coverage drops below the 50% gate, the task is considered FAILED.
- 🛡️ **Regression Check**: For every "fix" or "tweak", you MUST run the specific unit test for that module PLUS the `ManusAgent` integrated suite to ensure the core cognitive loop is stable.
- 📦 **Local Verification**: Use `sh scripts/run_quality_gate.sh` to simulate the CI pipeline locally before submitting.
