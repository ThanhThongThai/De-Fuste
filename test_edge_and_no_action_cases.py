from __future__ import annotations

import sys
import unittest
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import working_capital_engine_v6 as engine  # noqa: E402
import guardrails as gr  # noqa: E402


DATA_DIR = Path("/working_dir/c_7fb77a7d93d8b05f/user_uploaded_files/ttl=63d/user_uploaded")


class TestEdgeAndNoActionCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (DATA_DIR / "working_capital_cases.csv").exists():
            raise unittest.SkipTest("Không tìm thấy thư mục CSV dữ liệu.")
        cls.repo = engine.DatasetRepository(DATA_DIR)

    def test_missing_data_and_empty_tables_do_not_crash(self):
        sparse_case = {
            "case_id": "SME9001",
            "sme_id": "SME9001",
            "ngay_danh_gia": "",
            "ten_doanh_nghiep": "",
            "loai_hinh": "TNHH",
            "ma_nganh": "",
            "nganh": "",
            "tinh_thanh": "",
            "pham_vi_tu_van": "thi_truong",
            "so_thang_hoat_dong": "",
            "doanh_thu_12_thang_vnd": None,
            "loi_nhuan_gop_pct": "",
            "chi_phi_van_hanh_tren_doanh_thu": "",
            "chi_phi_van_hanh_thang_vnd": "",
            "tien_kha_dung_vnd": "100000000",
            "nhom_no_cic": "",
            "no_qua_han": "",
            "loai_tsbd": "khong",
            "gia_tri_tsbd_vnd": "",
        }
        empty_bundle = {
            "case": sparse_case,
            "weekly_cashflow": [],
            "receivables": [],
            "payables": [],
            "sales_orders": [],
            "recurring_expenses": [],
            "monthly_financials": [],
            "credit_file_items": [],
            "bank_accounts": [],
            "bank_transactions": [],
        }
        out = engine.evaluate_case(empty_bundle, self.repo.products)
        self.assertEqual(out["ma_quyet_dinh"], "khong_can_von")
        self.assertEqual(out["tom_tat_dong_tien"]["muc_an_toan_vnd"], 30_000_000)
        self.assertEqual(out["phuong_an_tin_dung_xep_hang"], [])
        self.assertEqual(out["phuong_an_phi_tin_dung"], [])
        self.assertEqual(out["checklist_giay_to"]["so_muc_thieu"], 0)
        self.assertIsNone(out["loi_ich_rong"])

    def test_conflicting_data_flagged_in_structural_analysis(self):
        ledger = engine.EvidenceLedger()
        case = {
            "case_id": "SME9002",
            "sme_id": "SME9002",
            "doanh_thu_12_thang_vnd": "20000000000",
            "loi_nhuan_gop_pct": "0.18",
            "chi_phi_van_hanh_tren_doanh_thu": "0.12",
            "tien_kha_dung_vnd": "500000000",
            "cong_no_xac_nhan_vnd": "2000000000",
        }
        cf = {
            "thieu_hut_thuc_te_vnd": 100_000_000,
            "muc_an_toan_vnd": 100_000_000,
            "nhu_cau_von_26_tuan_vnd": 200_000_000,
            "tuan_am_dau_tien": 4,
            "tuan_so_du_thap_nhat": 4,
        }
        # Cố tình tạo số liệu mâu thuẫn giữa bảng hồ sơ và bảng chi tiết
        monthly = [
            {
                "thang": f"2026-{m:02d}",
                "doanh_thu_vnd": "1000000000",  # Tổng 12 tỷ != 20 tỷ
                "gia_von_vnd": "900000000",      # Biên gộp 10% != 18%
                "chi_phi_van_hanh_vnd": "200000000",  # OpEx 20% != 12%
                "ebitda_vnd": "-100000000",
            }
            for m in range(1, 13)
        ]
        bank_accounts = [
            {"account_id": "ACC1", "loai_tien": "VND", "so_du_so_sach_vnd": "300000000"}  # 300M != 500M
        ]
        receivables = [
            {"con_lai_vnd": "1000000000", "trang_thai": "chua_den_han"}  # 1 tỷ != 2 tỷ
        ]
        analysis = engine.build_structural_deficit_analysis(
            case=case,
            cf=cf,
            monthly_financials=monthly,
            bank_accounts=bank_accounts,
            bank_transactions=[],
            receivables=receivables,
            payables=[],
            recurring_expenses=[],
            ledger=ledger,
        )
        types = {d["loai"] for d in analysis["mau_thuan_du_lieu_can_doi_chieu"]}
        self.assertIn("chenh_lech_doanh_thu_12_thang", types)
        self.assertIn("chenh_lech_bien_loi_nhuan_gop", types)
        self.assertIn("chenh_lech_ty_le_opex", types)
        self.assertIn("chenh_lech_so_du_ngan_hang", types)
        self.assertIn("chenh_lech_cong_no_phai_thu", types)

    def test_real_no_shortfall_cases(self):
        for cid in ["SME0003", "SME0015", "SME0023"]:
            bundle = self.repo.load_case_bundle(cid)
            out = engine.evaluate_case(bundle, self.repo.products)
            self.assertEqual(out["ma_quyet_dinh"], "khong_can_von", f"Sai quyết định ở {cid}")
            self.assertEqual(out["tom_tat_dong_tien"]["nhu_cau_von_26_tuan_vnd"], 0)
            self.assertEqual(out["phuong_an_tin_dung_xep_hang"], [])
            self.assertEqual(out["phuong_an_phi_tin_dung"], [])
            self.assertIsNone(out["loi_ich_rong"])

    def test_real_overdue_debt_cases_block_new_credit(self):
        for cid in ["SME0006", "SME0021"]:
            bundle = self.repo.load_case_bundle(cid)
            out = engine.evaluate_case(bundle, self.repo.products)
            self.assertEqual(out["phuong_an_tin_dung_xep_hang"], [], f"{cid} nợ quá hạn nhưng vẫn ra kênh vay!")
            self.assertIn(
                out["ma_quyet_dinh"],
                {"khong_du_dieu_kien_tin_dung", "khong_nen_vay_thieu_hut_co_cau", "khong_can_von"},
            )

    def test_real_household_business_cases_run_cleanly(self):
        for cid in ["SME1301", "SME1302", "SME1303"]:
            bundle = self.repo.load_case_bundle(cid)
            out = engine.evaluate_case(bundle, self.repo.products)
            self.assertEqual(out["ho_so_an_danh"]["loai_hinh"], "Hộ kinh doanh")
            self.assertEqual(out["ho_so_an_danh"]["pham_vi_tu_van"], "chi_vpbank")
            # Mọi sản phẩm xếp hạng phải thuộc VPBank
            for p in out["phuong_an_tin_dung_xep_hang"]:
                self.assertEqual(p["nha_cung_cap"], "VPBank")

    def test_real_usd_account_isolated_from_vnd(self):
        bundle = self.repo.load_case_bundle("SME0043")
        ledger = engine.EvidenceLedger()
        rec = engine._reconcile_bank_statements(
            bundle["case"],
            bundle["bank_accounts"],
            bundle["bank_transactions"],
            ledger,
        )
        self.assertGreaterEqual(rec["so_tai_khoan_usd_tach_rieng"], 1)
        self.assertGreater(rec["tong_so_du_usd_chua_quy_doi"], 0)
        self.assertEqual(rec["chenh_lech_so_du_tk_vs_ho_so_vnd"], 0)

    def test_guarded_agent_handles_no_action_and_overdue_cases(self):
        for cid in ["SME0003", "SME0006"]:
            session = gr.ScopedSession(f"WORK60-{cid}", cid)
            agent = gr.GuardedWorkingCapitalAgent(self.repo, session)
            res = agent.advise(cid)
            self.assertTrue(res["guardrails"]["passed"])
            self.assertTrue(res["pii_audit"]["prompt_clean"])
            self.assertTrue(res["pii_audit"]["log_clean"])
            self.assertIsInstance(res["answer"], str)
            self.assertGreater(len(res["answer"]), 20)


if __name__ == "__main__":
    unittest.main(verbosity=2)