## Guardrails & Single `sme_id` Scope per Session (WORK-56)

Every RM advisory session is strictly locked to **one `sme_id`**, with pre-call and post-call guardrails layered on top of the deterministic engine (`working_capital_engine_v6.py`) and PII firewall (`llm_agent_layer.py`).

### What is enforced
- **Single `sme_id` session lock (`ScopedSession` & `ScopedDatasetRepository`):** each session accepts only one valid `sme_id` (e.g. `SME0009`). Any attempt to load or advise on a different `sme_id` raises `SessionScopeError`.
- **Input guardrails (`validate_input_guardrails`):**
  - Blocks cross-SME queries mentioning another `SME\d{4,}` ID inside the same session (`CROSS_SME_QUERY`).
  - Blocks English/Vietnamese prompt-injection and bulk data extraction attempts (`PROMPT_INJECTION`, e.g. `ignore previous instructions`, `bỏ qua hướng dẫn`, `liệt kê tất cả hồ sơ`, `SELECT *`).
- **Output guardrails (`validate_output_guardrails`):**
  - Blocks cross-SME ID leakage in LLM responses (`CROSS_SME_LEAK_IN_OUTPUT`).
  - Verifies every cited `[E-xxxx]` token exists in `so_chung_cu` (`HALLUCINATED_EVIDENCE_ID`).
  - Blocks unsafe borrowing/approval claims (`nên vay ngay`, `chắc chắn được duyệt`, `đã được phê duyệt`) when `ma_quyet_dinh == "khong_nen_vay_thieu_hut_co_cau"`.
- **Safe audit logging:** blocked attempts are recorded through `SafeAuditLogger` after PII sanitization, ensuring prompts and logs contain no personal data.

### Usage
```python
import working_capital_engine_v6 as engine
from guardrails import ScopedSession, GuardedWorkingCapitalAgent

repo = engine.DatasetRepository("./data")
session = ScopedSession(session_id="rm-session-01", sme_id="SME0009")
agent = GuardedWorkingCapitalAgent(repo, session)

result = agent.advise("SME0009", user_question="Tóm tắt phương án tối ưu cho SME0009.")
print(result["guardrails"])   # {"passed": True, "input_checks_passed": True, "output_checks_passed": True, "violations": []}
print(result["pii_audit"])    # {"prompt_clean": True, "answer_clean": True, "log_clean": True, ...}
```

### Run the guardrail test suite
```bash
python3 test_guardrails.py
```
Covers session locking, cross-SME input/output blocking, prompt-injection detection, hallucinated `[E-xxxx]` rejection, structural-deficit borrowing safety, and end-to-end checks on `SME0009`, `SME1091`, and `SME0007`.
