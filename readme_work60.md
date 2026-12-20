## Edge Cases & No-Action Cases Test Results (WORK-60)

Verified that `working_capital_engine_v6.py` and `GuardedWorkingCapitalAgent` handle missing/conflicting inputs, overdue debt, household businesses, USD bank accounts, and zero-shortfall cases without errors.

### Run the suite
```bash
python3 test_edge_and_no_action_cases.py
```

### Verified test results (7/7 PASS — 10.382s)

| Test case | Scenario covered | Expected behavior | Result |
| --- | --- | --- | --- |
| `test_missing_data_and_empty_tables_do_not_crash` | Synthetic `SME9001` with empty/None fields and empty lists across all tables | Safe defaults (`muc_an_toan = 30,000,000` VND, `khong_can_von`, zero crash) | PASS |
| `test_conflicting_data_flagged_in_structural_analysis` | Synthetic `SME9002` with mismatched revenue, gross margin, OpEx, cash balance, and AR | Flags all 5 conflict types in `mau_thuan_du_lieu_can_doi_chieu` | PASS |
| `test_real_no_shortfall_cases` | Real cases `SME0003`, `SME0015`, `SME0023` | `ma_quyet_dinh = khong_can_von`, 0 credit/non-credit proposals, `loi_ich_rong = None` | PASS |
| `test_real_overdue_debt_cases_block_new_credit` | Real cases `SME0006`, `SME0021` (`no_qua_han = 1`) | Blocks all new credit options (`ranked = 0`), `khong_du_dieu_kien_tin_dung` | PASS |
| `test_real_household_business_cases_run_cleanly` | Real cases `SME1301`, `SME1302`, `SME1303` (`Hộ kinh doanh`, `chi_vpbank`) | Evaluates cleanly; all ranked options belong to VPBank | PASS |
| `test_real_usd_account_isolated_from_vnd` | Real case `SME0043` (has USD bank account) | Isolates USD balance from VND totals; VND reconciliation diff = `0` VND | PASS |
| `test_guarded_agent_handles_no_action_and_overdue_cases` | End-to-end `GuardedWorkingCapitalAgent` on `SME0003`, `SME0006` | `guardrails.passed = True`, `prompt_clean = True`, `log_clean = True` | PASS |

### Sample real-case outputs

| Case ID | Type | Scope | Decision | 26-week need (VND) | Lowest balance (VND) | Ranked credit options |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `SME0003` | DNTN | `thi_truong` | `khong_can_von` | 0 | 1,565,859,000 (W26) | 0 |
| `SME0015` | CP | `thi_truong` | `khong_can_von` | 0 | 3,512,597,000 (W2) | 0 |
| `SME0023` | TNHH MTV | `thi_truong` | `khong_can_von` | 0 | 5,516,994,000 (W4) | 0 |
| `SME0006` | CP | `thi_truong` | `khong_du_dieu_kien_tin_dung` | 1,096,000,000 | -795,125,000 (W2) | 0 |
| `SME0021` | TNHH | `thi_truong` | `khong_du_dieu_kien_tin_dung` | 1,129,000,000 | -896,772,000 (W2) | 0 |
| `SME1301` | Hộ kinh doanh | `chi_vpbank` | `vay_von_luu_dong` | 1,474,000,000 | -1,443,303,000 (W20) | 2 |
| `SME1302` | Hộ kinh doanh | `chi_vpbank` | `vay_von_luu_dong` | 1,051,000,000 | -1,020,743,000 (W20) | 2 |
| `SME1303` | Hộ kinh doanh | `chi_vpbank` | `vay_von_luu_dong` | 885,000,000 | -854,625,000 (W20) | 2 |
| `SME0043` | TNHH | `thi_truong` | `chiet_khau_chung_tu_xuat_khau` | 2,454,000,000 | -1,825,882,000 (W4) | 7 |
