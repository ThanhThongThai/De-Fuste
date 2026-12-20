# AI Working Capital Financing Agent

Deterministic working-capital financing engine, PII-safe LLM explanation layer, and session-scoped guardrails for Vietnamese SMEs and household businesses (`ngay_danh_gia`: **2026-12-03**). Built with **Python 3.10+ standard library only** — no external `pip` packages are required to run the engine, agent, guardrails, or test suites.

## Architecture
- `working_capital_engine_v6.py` — Reads CSV (streaming) or SQLite (`data/working_capital.sqlite`), computes 26-week cashflow forecasts & safety buffers, enforces all 10 Appendix A eligibility rules, ranks credit and non-credit options, suggests 2-product combos, computes net benefit, extracts missing document checklists, isolates USD accounts & `rut_von_chu` owner draws, runs 12-month P&L structural-deficit analysis, attaches VPBank Section 6.3 alternatives, and records every calculation in `EvidenceLedger` (`E-xxxx`).
- `llm_agent_layer.py` — PII firewall (`build_pii_registry`, `sanitize_for_llm`, `scan_for_pii`), `SafeAuditLogger`, grounded LLM prompt builder (`[E-xxxx]` citations + `co_so_lai_suat` disclaimers), and offline fallback explainer (**WORK-53**).
- `guardrails.py` — Locks each RM session to **one `sme_id`** (`ScopedSession`, `ScopedDatasetRepository`), blocks cross-SME queries/leaks, prompt injection, SQL dumps, hallucinated `[E-xxxx]` IDs, and unsafe borrowing claims on structural-deficit cases (**WORK-56**).

## Project Layout
```text
.
├── working_capital_engine_v6.py
├── llm_agent_layer.py
├── guardrails.py
├── test_working_capital_engine.py
├── test_llm_agent_layer.py
├── test_guardrails.py
├── test_edge_and_no_action_cases.py
├── data/                # CSV files + optional working_capital.sqlite
└── practice_set/        # practice_t1_cashflow.csv, practice_t1_eligibility.csv
```

## Quick Start (Clean Machine)

### 1. Prerequisites
- Python **3.10 or newer** (`python3 --version`).
- Dataset files placed under `./data/` (CSV files are sufficient; `./data/working_capital.sqlite` is auto-detected and preferred for faster queries).
- Practice benchmark files placed under `./practice_set/`.

### 2. Optional virtual environment
```bash
python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
```
*(No `pip install` needed — all modules use only the Python standard library.)*

### 3. Run a single case end-to-end (offline fallback mode)
```bash
python3 llm_agent_layer.py ./data SME0009
python3 llm_agent_layer.py ./data SME1091
python3 llm_agent_layer.py ./data SME0007
python3 llm_agent_layer.py ./data SME0003
```

### 4. Use the guarded, single-`sme_id` agent in Python
```python
import working_capital_engine_v6 as engine
from guardrails import ScopedSession, GuardedWorkingCapitalAgent

repo = engine.DatasetRepository("./data")
session = ScopedSession(session_id="rm-demo-01", sme_id="SME0009")
agent = GuardedWorkingCapitalAgent(repo, session)

result = agent.advise("SME0009", user_question="Tóm tắt phương án tối ưu cho SME0009.")
print(result["answer"])
print(result["pii_audit"])    # {"prompt_clean": True, "answer_clean": True, "log_clean": True, ...}
print(result["guardrails"])   # {"passed": True, "input_checks_passed": True, "output_checks_passed": True, "violations": []}
```

## Testing

### 1. Run all 4 automated test suites
```bash
python3 test_working_capital_engine.py
python3 test_llm_agent_layer.py
python3 test_guardrails.py
python3 test_edge_and_no_action_cases.py
```

### 2. Verify all 50 `practice_set/` benchmark cases
```bash
python3 test_working_capital_engine.py --verify ./data ./practice_set
```
Expected result:
- `Cashflow: 50/50 PASS`
- `Eligibility: 684/684 PASS`

### 3. Verified summary across test suites
| Suite | Scope | Result |
| --- | --- | --- |
| `test_working_capital_engine.py` | Cashflow buffer, Appendix A, USD/owner-draw isolation, combo, net benefit, checklist, Section 6.3, structural deficit | **9/9 PASS** |
| `test_working_capital_engine.py --verify` | Full 50-case `practice_set` benchmark | **50/50 Cashflow, 684/684 Eligibility PASS** |
| `test_llm_agent_layer.py` | Zero PII in prompts, answers, and logs (**WORK-53**) | **2/2 PASS** |
| `test_guardrails.py` | Single `sme_id` lock, cross-SME blocking, prompt injection, hallucinated `[E-xxxx]`, structural-deficit safety (**WORK-56**) | **4/4 PASS** |
| `test_edge_and_no_action_cases.py` | Missing/conflicting inputs, no-shortfall, overdue debt, household business, USD isolation (**WORK-60**) | **7/7 PASS** |

## Testing Section: 4 Representative Cases

| Case ID | Profile & Scope | Scenario | Expected Decision | 26-Week Need / Lowest Balance (VND) | Key Output & Verification |
| --- | --- | --- | --- | --- | --- |
| **`SME0009`** | Enterprise (`thi_truong`) | Needs working capital; multi-bank options | `vay_von_luu_dong` | Need: `5,306,000,000` / Min: `-4,959,512,000` (W4) | Top 1: `P-MB-WC` (`84.25` pts, cost `232,208,004`). Combo `P-EXIST + P-MB-WC` saves `473,502`. Section 6.3 VPBank: `P-VPB-REV` #2 (`81.98` pts). PII masked, guardrails pass. |
| **`SME1091`** | Enterprise (`chi_vpbank`) | VPBank-only confirmed receivables | `bao_thanh_toan` | Need: `4,035,000,000` / Min: `-3,157,704,000` (W4) | Top 1: `P-VPB-FACT` (`89.64` pts, cost `116,097,452`). Combo `P-VPB-LIMIT + P-VPB-FACT` saves `1,441,353`. Missing docs listed from `ten_ho_so`. |
| **`SME0007`** | Enterprise (`thi_truong`) | Structural deficit (negative EBITDA) | `khong_nen_vay_thieu_hut_co_cau` | Need: `3,349,000,000` / Min: `-3,076,525,000` (W26) | `phuong_an_tin_dung_xep_hang` is empty; 6 eligible products separated into `san_pham_ngan_hang_san_sang_duyet`. 12M EBITDA: `-2,772,152,000` (12/12 months negative). VND bank diff: `0`. Guardrail blocks borrowing advice. |
| **`SME0003`** | DNTN (`thi_truong`) | No-action / sufficient cashflow | `khong_can_von` | Need: `0` / Min: `1,565,859,000` (W26) | Zero credit/non-credit proposals, `loi_ich_rong = None`. Runs cleanly through `GuardedWorkingCapitalAgent` with `pii_audit` and `guardrails` all `True`. |

## Security & Data Notes
- **Data is synthetic:** tax IDs start with `SYN`, account numbers start with `880`, USD/VND rate is fixed at `25,400`, and USD accounts are never summed into VND balances.
- **Rate basis transparency:** only `co_so_lai_suat = "cong_khai"` (`P-VPB-OD-HDDT`: `1.7%/month`, shown as `0.204/year` for comparison) reflects public website figures; all others are illustrative or existing-limit rates.
- **Zero PII in prompts/logs:** `llm_agent_layer.py` masks enterprise names, MST, bank accounts, counterparties, emails, Vietnamese phone numbers, and 12-digit IDs before building LLM prompts or writing audit logs.
- **Note for external runners:** `test_llm_agent_layer.py`, `test_guardrails.py`, and `test_edge_and_no_action_cases.py` default `DATA_DIR` to the repo path when running locally; update `DATA_DIR = Path("./data")` at the top of each test file if your dataset lives in `./data`.
