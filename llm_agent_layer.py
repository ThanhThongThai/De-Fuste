from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Optional, Tuple

import working_capital_engine_v6 as engine


# ==============================================================================
# 1. TƯỜNG LỬA CHE PII (PII FIREWALL) CHO PROMPT & LOG
# ==============================================================================
_MST_PATTERN = re.compile(r"\bSYN\d{4,}\b", re.IGNORECASE)
_BANK_ACCT_PATTERN = re.compile(r"\b880\d{5,}\b")
_EMAIL_PATTERN = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_VN_PATTERN = re.compile(r"(?:\+84|0)(?:3|5|7|8|9)\d{8}\b")
_CCCD_PATTERN = re.compile(r"\b\d{12}\b")

PII_KEY_TOKENS = {
    "ten_doanh_nghiep",
    "ma_so_thue",
    "ma_so_thue_gia_lap",
    "so_tai_khoan",
    "so_tai_khoan_gia_lap",
    "ten_khach_hang",
    "ten_nha_cung_cap",
    "email",
    "so_dien_thoai",
    "phone",
    "cccd",
    "cmnd",
    "dia_chi",
}


def build_pii_registry(bundle: Dict[str, Any]) -> Dict[str, str]:
    """
    Thu thập toàn bộ chuỗi định danh cần chặn từ bundle hồ sơ trước khi gửi sang LLM/log.
    """
    case = bundle.get("case", {})
    sme_id = str(case.get("sme_id", "UNKNOWN")).strip()
    registry: Dict[str, str] = {}

    ten_dn = str(case.get("ten_doanh_nghiep", "")).strip()
    if ten_dn:
        registry[ten_dn] = f"[DN_{sme_id}]"

    mst = str(case.get("ma_so_thue_gia_lap", "")).strip()
    if mst:
        registry[mst] = "[MST_AN_DANH]"

    for idx, acc in enumerate(bundle.get("bank_accounts", []), start=1):
        stk = str(acc.get("so_tai_khoan_gia_lap", "")).strip()
        if stk:
            registry[stk] = f"[STK_{idx}]"

    for row_list, key, prefix in [
        (bundle.get("receivables", []), "ten_khach_hang", "KH"),
        (bundle.get("sales_orders", []), "ten_khach_hang", "KH"),
        (bundle.get("payables", []), "ten_nha_cung_cap", "NCC"),
    ]:
        seen = 0
        for row in row_list:
            name = str(row.get(key, "")).strip()
            if name and name not in registry:
                seen += 1
                registry[name] = f"[{prefix}_{seen:02d}]"

    return registry


def _sanitize_text(text: str, registry: Dict[str, str]) -> str:
    """Thay thế chuỗi nhạy cảm theo danh sách registry trước, sau đó quét regex."""
    out = text
    # Thay chuỗi dài trước để tránh khớp một phần
    for secret, token in sorted(registry.items(), key=lambda x: -len(x[0])):
        if secret:
            out = out.replace(secret, token)
    out = _MST_PATTERN.sub("[MST_AN_DANH]", out)
    out = _BANK_ACCT_PATTERN.sub("[STK_AN_DANH]", out)
    out = _EMAIL_PATTERN.sub("[EMAIL_AN_DANH]", out)
    out = _PHONE_VN_PATTERN.sub("[SDT_AN_DANH]", out)
    out = _CCCD_PATTERN.sub("[CCCD_AN_DANH]", out)
    return out


def sanitize_for_llm(obj: Any, registry: Dict[str, str]) -> Any:
    """Ẩn danh đệ quy mọi chuỗi, dict, list trước khi đưa vào prompt hoặc log."""
    if isinstance(obj, str):
        return _sanitize_text(obj, registry)
    if isinstance(obj, dict):
        cleaned: Dict[str, Any] = {}
        for k, v in obj.items():
            key_str = str(k)
            key_low = key_str.lower()
            if key_low in PII_KEY_TOKENS:
                if "ten_doanh_nghiep" in key_low:
                    cleaned[key_str] = "[DN_AN_DANH]"
                elif "ma_so_thue" in key_low:
                    cleaned[key_str] = "[MST_AN_DANH]"
                elif "so_tai_khoan" in key_low:
                    cleaned[key_str] = "[STK_AN_DANH]"
                else:
                    cleaned[key_str] = "[DA_AN_DANH]"
            else:
                cleaned[key_str] = sanitize_for_llm(v, registry)
        return cleaned
    if isinstance(obj, list):
        return [sanitize_for_llm(item, registry) for item in obj]
    return obj


def scan_for_pii(payload: Any, registry: Dict[str, str]) -> List[str]:
    """
    Quét kiểm chứng xem prompt/log còn sót dữ liệu cá nhân hay định danh gốc không.
    Trả về danh sách cảnh báo (rỗng = sạch 100%).
    """
    text = payload if isinstance(payload, str) else json.dumps(payload, ensure_ascii=False)
    findings: List[str] = []

    for secret in registry:
        if len(secret) >= 3 and secret in text:
            findings.append(f"RAW_ENTITY:{registry[secret]}")

    if _MST_PATTERN.search(text):
        findings.append("REGEX_MST_SYN")
    if _BANK_ACCT_PATTERN.search(text):
        findings.append("REGEX_BANK_ACCOUNT_880")
    if _EMAIL_PATTERN.search(text):
        findings.append("REGEX_EMAIL")
    if _PHONE_VN_PATTERN.search(text):
        findings.append("REGEX_PHONE_VN")
    if _CCCD_PATTERN.search(text):
        findings.append("REGEX_CCCD_12")

    return sorted(set(findings))


# ==============================================================================
# 2. GHI LOG AN TOÀN (SAFE AUDIT LOGGER)
# ==============================================================================
class SafeAuditLogger:
    """Lưu lịch sử gọi LLM đã qua PII firewall, tuyệt đối không ghi dữ liệu thô."""

    def __init__(self) -> None:
        self.entries: List[Dict[str, Any]] = []

    def record(
        self,
        case_id: str,
        event: str,
        metadata: Dict[str, Any],
        registry: Dict[str, str],
    ) -> Dict[str, Any]:
        safe_meta = sanitize_for_llm(metadata, registry)
        leaks = scan_for_pii(safe_meta, registry)
        if leaks:
            raise ValueError(f"Phát hiện rò rỉ PII trong log ({case_id}): {leaks}")

        entry = {
            "ts_utc": datetime.now(timezone.utc).isoformat(),
            "case_id": case_id,
            "event": event,
            "pii_clean": True,
            "metadata": safe_meta,
        }
        self.entries.append(entry)
        return entry


# ==============================================================================
# 3. XÂY DỰNG PROMPT CHO TẦNG DIỄN GIẢI LLM (BÁM SÁT EVIDENCE LEDGER)
# ==============================================================================
SYSTEM_PROMPT_VI = """Bạn là trợ lý phân tích vốn lưu động cho chuyên viên quan hệ khách hàng (RM) tại Việt Nam.
Quy tắc bắt buộc:
1. Chỉ sử dụng số liệu nằm trong JSON ngữ cảnh. Tuyệt đối không tự bịa số liệu hay lãi suất.
2. Mọi con số tài chính nêu trong câu trả lời phải gắn đúng mã chứng cứ [E-xxxx] từ so_chung_cu.
3. Giữ nguyên nhãn cơ sở lãi suất: phân biệt rõ số 'cong_khai' (ví dụ P-VPB-OD-HDDT: 1,7%/tháng quy đổi x12 = 20,4%/năm để so sánh, không phải lãi suất năm niêm yết), 'mot_phan_cong_khai' và 'minh_hoa'.
4. Nếu ma_quyet_dinh == 'khong_nen_vay_thieu_hut_co_cau': phải khuyến nghị KHÔNG vay mới, chỉ dẫn số liệu P&L 12 tháng / đòn bẩy hòa vốn và chỉ nhắc tới san_pham_ngan_hang_san_sang_duyet như thông tin tham chiếu khả năng đáp ứng hồ sơ.
5. Nếu có canh_bao_cua_so_thieu_hut (lỗ hổng chỉ ở tuần 14-26), phải nêu rõ 13 tuần đầu chưa thiếu tiền.
6. Nếu có phuong_an_vpbank_thay_the_muc_6_3, phải trình bày phần so sánh và điều kiện để VPBank trở thành lựa chọn tốt hơn.
7. Tuyệt đối không suy đoán hoặc tái tạo tên thật doanh nghiệp, mã số thuế hay số tài khoản đã ẩn danh."""


def build_llm_messages(
    eval_result: Dict[str, Any],
    registry: Dict[str, str],
    user_question: str = "Hãy tóm tắt khuyến nghị vốn lưu động, so sánh phương án, lợi ích ròng và giấy tờ còn thiếu cho hồ sơ này.",
) -> Tuple[List[Dict[str, str]], List[str]]:
    """
    Tạo cặp messages (system, user) đã ẩn danh PII hoàn toàn.
    Trả về (messages, pii_findings).
    """
    compact_context = {
        "ho_so_an_danh": eval_result["ho_so_an_danh"],
        "ma_quyet_dinh": eval_result["ma_quyet_dinh"],
        "man_1_tong_quan": eval_result["rm_ui_payload"]["man_1_tong_quan"],
        "man_2_so_sanh_phuong_an": eval_result["rm_ui_payload"]["man_2_so_sanh_phuong_an"],
        "loi_ich_rong": eval_result["loi_ich_rong"],
        "checklist_giay_to_thieu": eval_result["checklist_giay_to"]["giay_to_con_thieu"],
        "phan_tich_thieu_hut_co_cau": (
            {
                "ket_luan": eval_result["phan_tich_thieu_hut_co_cau"]["ket_luan"],
                "pnl_12_thang": {
                    k: v
                    for k, v in eval_result["phan_tich_thieu_hut_co_cau"]["pnl_12_thang"].items()
                    if k != "chi_tiet_tung_thang"
                },
                "don_bay_hoa_von": eval_result["phan_tich_thieu_hut_co_cau"]["don_bay_hoa_von"],
                "khuyen_nghi_tai_cau_truc": eval_result["phan_tich_thieu_hut_co_cau"]["khuyen_nghi_tai_cau_truc"],
            }
            if eval_result["phan_tich_thieu_hut_co_cau"]
            else None
        ),
        "so_chung_cu": eval_result["so_chung_cu"],
    }

    safe_context = sanitize_for_llm(compact_context, registry)
    safe_question = sanitize_for_llm(user_question, registry)

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT_VI},
        {
            "role": "user",
            "content": (
                f"Câu hỏi RM: {safe_question}\n\n"
                f"Dữ liệu đã tính & ẩn danh (JSON):\n"
                f"{json.dumps(safe_context, ensure_ascii=False, indent=2)}"
            ),
        },
    ]
    leaks = scan_for_pii(messages, registry)
    if leaks:
        raise ValueError(f"Chặn gửi LLM do còn sót PII trong prompt: {leaks}")
    return messages, leaks


def _default_fallback_explainer(eval_result: Dict[str, Any]) -> str:
    """Bản diễn giải offline tất định khi chưa gắn API key LLM (hữu ích khi demo)."""
    cf = eval_result["tom_tat_dong_tien"]
    ev = cf["evidence"]
    ho_so = eval_result["ho_so_an_danh"]
    decision = eval_result["ma_quyet_dinh"]

    lines = [
        f"Hồ sơ {ho_so['ten_doanh_nghiep_an_danh']} ({ho_so['pham_vi_tu_van']}) — Quyết định: `{decision}`.",
        (
            f"- Dòng tiền 26 tuần: đáy {cf['so_du_thap_nhat_vnd']:,.0f} VND tại tuần {cf['tuan_so_du_thap_nhat']} "
            f"[{ev['so_du_thap_nhat_vnd']}], mức an toàn {cf['muc_an_toan_vnd']:,.0f} VND [{ev['muc_an_toan_vnd']}], "
            f"nhu cầu vốn {cf['nhu_cau_von_26_tuan_vnd']:,.0f} VND [{ev['nhu_cau_von_26_tuan_vnd']}]."
        ),
    ]

    if cf.get("canh_bao_cua_so_thieu_hut"):
        lines.append(f"- Lưu ý cửa sổ: {cf['canh_bao_cua_so_thieu_hut']}")

    if decision == "khong_nen_vay_thieu_hut_co_cau" and eval_result["phan_tich_thieu_hut_co_cau"]:
        pnl = eval_result["phan_tich_thieu_hut_co_cau"]["pnl_12_thang"]
        lines.append(
            f"- Không nên vay mới: EBITDA 12 tháng đạt {pnl['ebitda_vnd']:,.0f} VND [{pnl['evidence']['ebitda_12_thang_vnd']}] "
            f"({pnl['so_thang_ebitda_am']}/{pnl['so_thang_du_lieu']} tháng âm)."
        )
    elif eval_result["phuong_an_tin_dung_xep_hang"]:
        top = eval_result["phuong_an_tin_dung_xep_hang"][0]
        lines.append(
            f"- Kênh đề xuất: {top['ma_san_pham']} ({top['ten_san_pham']}), tài trợ {top['so_tien_de_xuat_vnd']:,.0f} VND "
            f"[{top['evidence']['so_tien_de_xuat_vnd']}], chi phí {top['chi_phi_uoc_tinh_vnd']:,.0f} VND "
            f"[{top['evidence']['chi_phi_uoc_tinh_vnd']}] ({top['co_so_lai_suat']})."
        )
        if eval_result.get("goi_y_ket_hop"):
            cb = eval_result["goi_y_ket_hop"]
            lines.append(
                f"- Gợi ý kết hợp: {cb['kenh_1']['ma_san_pham']} + {cb['kenh_2']['ma_san_pham']} "
                f"(tổng chi phí {cb['tong_chi_phi_uoc_tinh_vnd']:,.0f} VND [{cb['evidence']['tong_chi_phi_uoc_tinh_vnd']}], "
                f"chênh lệch {cb['chenh_lech_chi_phi_so_voi_top1_vnd']:+,.0f} VND so với đơn lẻ)."
            )
        if eval_result.get("loi_ich_rong"):
            nb = eval_result["loi_ich_rong"]
            lines.append(
                f"- Lợi ích ròng ước tính: {nb['loi_ich_rong_tham_chieu_vnd']:,.0f} VND "
                f"[{nb['evidence']['loi_ich_rong_tham_chieu_vnd']}]."
            )

    if eval_result.get("phuong_an_vpbank_thay_the_muc_6_3"):
        vpb = eval_result["phuong_an_vpbank_thay_the_muc_6_3"]
        lines.append(f"- Mục 6.3 VPBank: {vpb['so_sanh']}")

    missing = [x["ten_giay_to"] for x in eval_result["checklist_giay_to"]["giay_to_con_thieu"]]
    if missing:
        lines.append(f"- Giấy tờ cần bổ sung: {', '.join(missing)}.")

    return "\n".join(lines)


# ==============================================================================
# 4. BỘ ĐIỀU PHỐI AGENT (ENGINE -> PII FIREWALL -> LLM -> SAFE LOG)
# ==============================================================================
class WorkingCapitalAgent:
    """
    Điều phối trọn luồng cho WORK-53:
    Nạp hồ sơ -> Tính toán cứng (v6) -> Ẩn danh PII -> Tạo prompt -> Gọi LLM (hoặc fallback offline) -> Ghi log sạch.
    """

    def __init__(
        self,
        repo: engine.DatasetRepository,
        llm_caller: Optional[Callable[[List[Dict[str, str]]], str]] = None,
        audit_logger: Optional[SafeAuditLogger] = None,
    ) -> None:
        self.repo = repo
        self.llm_caller = llm_caller
        self.audit_logger = audit_logger or SafeAuditLogger()

    def advise(
        self,
        case_id: str,
        user_question: str = "Hãy tóm tắt khuyến nghị vốn lưu động, so sánh phương án, lợi ích ròng và giấy tờ còn thiếu cho hồ sơ này.",
    ) -> Dict[str, Any]:
        bundle = self.repo.load_case_bundle(case_id)
        registry = build_pii_registry(bundle)
        eval_result = engine.evaluate_case(bundle, self.repo.products)

        messages, prompt_leaks = build_llm_messages(eval_result, registry, user_question)

        if self.llm_caller is not None:
            raw_answer = self.llm_caller(messages)
            mode = "llm_live"
        else:
            raw_answer = _default_fallback_explainer(eval_result)
            mode = "offline_fallback"

        safe_answer = sanitize_for_llm(raw_answer, registry)
        answer_leaks = scan_for_pii(safe_answer, registry)

        log_entry = self.audit_logger.record(
            case_id=eval_result["ho_so_an_danh"]["case_id"],
            event="agent_advise",
            metadata={
                "mode": mode,
                "ma_quyet_dinh": eval_result["ma_quyet_dinh"],
                "prompt_leaks": prompt_leaks,
                "answer_leaks": answer_leaks,
                "prompt_char_len": sum(len(m["content"]) for m in messages),
                "user_question": user_question,
                "answer_preview": safe_answer[:200],
            },
            registry=registry,
        )

        return {
            "case_id": eval_result["ho_so_an_danh"]["case_id"],
            "mode": mode,
            "ma_quyet_dinh": eval_result["ma_quyet_dinh"],
            "answer": safe_answer,
            "messages": messages,
            "pii_audit": {
                "prompt_clean": len(prompt_leaks) == 0,
                "answer_clean": len(answer_leaks) == 0,
                "log_clean": log_entry["pii_clean"],
                "masked_entity_count": len(registry),
            },
            "log_entry": log_entry,
            "rm_ui_payload": eval_result["rm_ui_payload"],
        }


if __name__ == "__main__":
    import sys

    data_root = sys.argv[1] if len(sys.argv) > 1 else "."
    case_id = sys.argv[2] if len(sys.argv) > 2 else "SME0009"
    repo = engine.DatasetRepository(data_root)
    agent = WorkingCapitalAgent(repo)
    res = agent.advise(case_id)
    print(res["answer"])
    print("\n--- PII AUDIT ---")
    print(json.dumps(res["pii_audit"], ensure_ascii=False, indent=2))