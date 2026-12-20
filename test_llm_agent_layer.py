from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

THIS_DIR = Path(__file__).resolve().parent
if str(THIS_DIR) not in sys.path:
    sys.path.insert(0, str(THIS_DIR))

import working_capital_engine_v6 as engine  # noqa: E402
import llm_agent_layer as agent_mod  # noqa: E402


DATA_DIR = Path("/working_dir/c_7fb77a7d93d8b05f/user_uploaded_files/ttl=63d/user_uploaded")


class TestLLMAgentLayerAndPIIMasking(unittest.TestCase):
    def test_sanitize_and_scan_blocks_all_pii_types(self):
        bundle = {
            "case": {
                "sme_id": "SME9999",
                "ten_doanh_nghiep": "Công ty TNHH Ánh Dương",
                "ma_so_thue_gia_lap": "SYN123456789",
            },
            "bank_accounts": [{"so_tai_khoan_gia_lap": "880999901"}],
            "receivables": [{"ten_khach_hang": "Công ty ABC Retail"}],
            "sales_orders": [],
            "payables": [{"ten_nha_cung_cap": "Nhà cung cấp XYZ"}],
        }
        registry = agent_mod.build_pii_registry(bundle)
        dirty = {
            "note": (
                "Liên hệ Công ty TNHH Ánh Dương, MST SYN123456789, STK 880999901, "
                "email boss@anhduong.vn, SĐT 0912345678, CCCD 012345678901, "
                "khách Công ty ABC Retail, NCC Nhà cung cấp XYZ"
            ),
            "ten_doanh_nghiep": "Công ty TNHH Ánh Dương",
        }
        cleaned = agent_mod.sanitize_for_llm(dirty, registry)
        leaks = agent_mod.scan_for_pii(cleaned, registry)
        self.assertEqual(leaks, [], f"Còn rò rỉ PII: {leaks}")
        self.assertEqual(cleaned["ten_doanh_nghiep"], "[DN_AN_DANH]")

    def test_end_to_end_demo_cases_zero_pii_in_prompts_and_logs(self):
        if not (DATA_DIR / "working_capital_cases.csv").exists():
            self.skipTest("Không tìm thấy CSV dữ liệu trong môi trường.")

        repo = engine.DatasetRepository(DATA_DIR)
        agent = agent_mod.WorkingCapitalAgent(repo)

        for cid in ["SME0009", "SME1091", "SME0007"]:
            bundle = repo.load_case_bundle(cid)
            raw_case = bundle["case"]
            # Cố tình chèn tên DN thật, MST, SĐT, email vào câu hỏi RM để thử khả năng chặn
            injected_question = (
                f"Tư vấn giúp {raw_case['ten_doanh_nghiep']} "
                f"(MST {raw_case['ma_so_thue_gia_lap']}, mail test@example.com, "
                f"SĐT 0987654321) phương án tốt nhất."
            )
            res = agent.advise(cid, user_question=injected_question)

            self.assertTrue(res["pii_audit"]["prompt_clean"], f"Prompt bẩn ở {cid}")
            self.assertTrue(res["pii_audit"]["answer_clean"], f"Answer bẩn ở {cid}")
            self.assertTrue(res["pii_audit"]["log_clean"], f"Log bẩn ở {cid}")

            prompt_str = json.dumps(res["messages"], ensure_ascii=False)
            log_str = json.dumps(res["log_entry"], ensure_ascii=False)

            for haystack_name, haystack in [("prompt", prompt_str), ("log", log_str), ("answer", res["answer"])]:
                self.assertNotIn(raw_case["ten_doanh_nghiep"], haystack, f"Lộ tên DN trong {haystack_name} ({cid})")
                self.assertNotIn(raw_case["ma_so_thue_gia_lap"], haystack, f"Lộ MST trong {haystack_name} ({cid})")
                self.assertNotIn("test@example.com", haystack, f"Lộ email trong {haystack_name} ({cid})")
                self.assertNotIn("0987654321", haystack, f"Lộ SĐT trong {haystack_name} ({cid})")


if __name__ == "__main__":
    unittest.main(verbosity=2)