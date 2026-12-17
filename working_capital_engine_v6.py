from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import csv
import json
import math
import sqlite3


# ==============================================================================
# 0. TIỆN ÍCH CHUYỂN ĐỔI AN TOÀN, SỔ CHỨNG CỨ (EVIDENCE LEDGER) & CHE PII
# ==============================================================================
def _to_float(val: Any, default: float = 0.0) -> float:
    """Chuyển đổi an toàn sang float, tránh lỗi khi gặp chuỗi rỗng hoặc None."""
    if val is None:
        return default
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().replace(",", "")
    if not s:
        return default
    try:
        return float(s)
    except ValueError:
        return default


def _to_int(val: Any, default: int = 0) -> int:
    """Chuyển đổi an toàn sang int."""
    return int(round(_to_float(val, float(default))))


def _month_sort_key(val: Any) -> Tuple[int, str]:
    """Hỗ trợ sắp xếp cột thang dù ở dạng số ('1'..'12') hay chuỗi ('2025-12')."""
    s = str(val or "").strip()
    if s.isdigit():
        return (0, f"{int(s):04d}")
    return (1, s)


class EvidenceLedger:
    """Lưu trữ mọi phép tính định lượng kèm công thức và nguồn bảng/cột để UI truy vết."""

    def __init__(self) -> None:
        self._seq = 0
        self.items: Dict[str, Dict[str, Any]] = {}

    def add(self, label: str, value: Any, unit: str, formula: str, source: str) -> str:
        self._seq += 1
        eid = f"E-{self._seq:04d}"
        self.items[eid] = {
            "evidence_id": eid,
            "label": label,
            "value": value,
            "unit": unit,
            "formula": formula,
            "source": source,
        }
        return eid


def mask_pii_payload(case_row: Dict[str, Any]) -> Dict[str, Any]:
    """Ẩn danh thông tin nhận diện trước khi đưa sang tầng diễn giải LLM."""
    return {
        "case_id": case_row.get("case_id", ""),
        "sme_id": case_row.get("sme_id", ""),
        "ten_doanh_nghiep_an_danh": f"[DN_{case_row.get('sme_id', 'UNKNOWN')}]",
        "ma_so_thue_an_danh": "[MST_AN_DANH]",
        "loai_hinh": case_row.get("loai_hinh", ""),
        "nganh": case_row.get("nganh", ""),
        "tinh_thanh": case_row.get("tinh_thanh", ""),
        "pham_vi_tu_van": case_row.get("pham_vi_tu_van", ""),
    }


RATE_BASIS_NOTES = {
    "cong_khai": "Số công khai trên website VPBank (ví dụ Hilo: 1,7%/tháng quy đổi x12 = 20,4%/năm để so sánh, không phải lãi suất năm niêm yết).",
    "mot_phan_cong_khai": "Trần hạn mức công khai, lãi suất trong bộ dữ liệu là mức minh họa.",
    "theo_han_muc_da_cap": "Sử dụng lãi suất hạn mức hiện hữu ghi nhận trên hồ sơ.",
    "minh_hoa": "Lãi suất minh họa phục vụ so sánh, không phải biểu phí chính thức.",
}


def get_rate_basis_note(co_so_lai_suat: str) -> str:
    key = str(co_so_lai_suat or "minh_hoa").strip()
    return RATE_BASIS_NOTES.get(key, RATE_BASIS_NOTES["minh_hoa"])


# ==============================================================================
# 1. TẦNG ĐỌC DỮ LIỆU TỪ THƯ MỤC DATA/ (STREAM CSV HOẶC SQLITE)
# ==============================================================================
class DatasetRepository:
    """Đọc dữ liệu chuẩn theo DATA_DICTIONARY.md, hỗ trợ cả thư mục CSV (stream) và SQLite."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir)
        self.data_dir = self.root / "data" if (self.root / "data").exists() else self.root
        self.products = self._read_csv("financing_products.csv")
        self.pain_points = (
            self._read_csv("pain_points.csv")
            if (self.data_dir / "pain_points.csv").exists()
            else []
        )

    def _read_csv(self, filename: str) -> List[Dict[str, str]]:
        """Dùng cho bảng danh mục nhỏ (financing_products, pain_points, working_capital_cases)."""
        path = self.data_dir / filename
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

    def stream_filter_csv(self, filename: str, sme_id: str) -> List[Dict[str, str]]:
        """
        Đọc file CSV lớn theo từng dòng (streaming) để chỉ giữ lại dòng thuộc đúng sme_id.
        Tránh nạp toàn bộ bank_transactions.csv / sales_orders.csv vào RAM.
        """
        path = self.data_dir / filename
        if not path.exists():
            return []
        target = str(sme_id).strip()
        rows: List[Dict[str, str]] = []
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for row in reader:
                if str(row.get("sme_id", "")).strip() == target:
                    rows.append(row)
        return rows

    def load_case_bundle(self, case_id: str) -> Dict[str, Any]:
        """Nạp đầy đủ dữ liệu cho đúng 1 hồ sơ (cô lập hoàn toàn theo sme_id)."""
        sqlite_path = self.data_dir / "working_capital.sqlite"
        if sqlite_path.exists():
            return self._load_from_sqlite(sqlite_path, case_id)
        return self._load_from_csv(case_id)

    def _load_from_sqlite(self, sqlite_path: Path, case_id: str) -> Dict[str, Any]:
        conn = sqlite3.connect(str(sqlite_path))
        conn.row_factory = sqlite3.Row
        try:
            cur = conn.cursor()
            cur.execute(
                "SELECT * FROM working_capital_cases WHERE case_id = ? OR sme_id = ?",
                (case_id, case_id),
            )
            row = cur.fetchone()
            if not row:
                raise KeyError(f"Không tìm thấy hồ sơ {case_id} trong working_capital_cases")
            case_dict = dict(row)
            sme_id = case_dict["sme_id"]

            def fetch_all(table: str) -> List[Dict[str, Any]]:
                try:
                    cur.execute(f"SELECT * FROM {table} WHERE sme_id = ?", (sme_id,))
                    return [dict(r) for r in cur.fetchall()]
                except sqlite3.OperationalError:
                    return []

            return {
                "case": case_dict,
                "weekly_cashflow": sorted(
                    fetch_all("weekly_cashflow_forecast"),
                    key=lambda r: _to_int(r.get("tuan")),
                ),
                "receivables": fetch_all("accounts_receivable"),
                "payables": fetch_all("accounts_payable"),
                "sales_orders": fetch_all("sales_orders"),
                "recurring_expenses": fetch_all("recurring_expenses"),
                "monthly_financials": sorted(
                    fetch_all("monthly_financials"),
                    key=lambda r: _month_sort_key(r.get("thang")),
                ),
                "credit_file_items": fetch_all("credit_file_items"),
                "bank_accounts": fetch_all("bank_accounts"),
                "bank_transactions": sorted(
                    fetch_all("bank_transactions"),
                    key=lambda r: str(r.get("ngay", "")),
                ),
            }
        finally:
            conn.close()

    def _load_from_csv(self, case_id: str) -> Dict[str, Any]:
        cases_path = self.data_dir / "working_capital_cases.csv"
        target = str(case_id).strip()
        case_dict: Optional[Dict[str, str]] = None
        with cases_path.open("r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                if (
                    str(row.get("case_id", "")).strip() == target
                    or str(row.get("sme_id", "")).strip() == target
                ):
                    case_dict = row
                    break
        if case_dict is None:
            raise KeyError(f"Không tìm thấy hồ sơ {case_id} trong working_capital_cases.csv")
        sme_id = case_dict["sme_id"]

        return {
            "case": case_dict,
            "weekly_cashflow": sorted(
                self.stream_filter_csv("weekly_cashflow_forecast.csv", sme_id),
                key=lambda r: _to_int(r.get("tuan")),
            ),
            "receivables": self.stream_filter_csv("accounts_receivable.csv", sme_id),
            "payables": self.stream_filter_csv("accounts_payable.csv", sme_id),
            "sales_orders": self.stream_filter_csv("sales_orders.csv", sme_id),
            "recurring_expenses": self.stream_filter_csv("recurring_expenses.csv", sme_id),
            "monthly_financials": sorted(
                self.stream_filter_csv("monthly_financials.csv", sme_id),
                key=lambda r: _month_sort_key(r.get("thang")),
            ),
            "credit_file_items": self.stream_filter_csv("credit_file_items.csv", sme_id),
            "bank_accounts": self.stream_filter_csv("bank_accounts.csv", sme_id),
            "bank_transactions": sorted(
                self.stream_filter_csv("bank_transactions.csv", sme_id),
                key=lambda r: str(r.get("ngay", "")),
            ),
        }


# ==============================================================================
# 2. TÍNH DÒNG TIỀN 26 TUẦN, MỨC AN TOÀN & NHU CẦU VỐN
# ==============================================================================
def compute_cashflow_and_need(
    case: Dict[str, Any],
    weekly_rows: List[Dict[str, Any]],
    ledger: Optional[EvidenceLedger] = None,
) -> Dict[str, Any]:
    """
    Tính chính xác theo Phụ lục A & docs/recommendation-logic.md:
    - B(0) = tien_kha_dung_vnd
    - B(k) = B(k-1) + thu_ky_vong_vnd - chi_ky_vong_vnd (k = 1..26)
    - Mức an toàn = round(max(14/30 * chi_phi_van_hanh_thang_vnd, 30_000_000), -3)
    - Nhu cầu = ceil_million(max(0, mức an toàn - số dư thấp nhất))
    Tách bạch thiếu hụt thực tế (max(0, -min_bal_26)), phần đệm an toàn và cảnh báo tuần 14-26.
    """
    ledger = ledger or EvidenceLedger()
    opening_vnd = _to_int(case.get("tien_kha_dung_vnd"))
    opex_month_vnd = _to_float(case.get("chi_phi_van_hanh_thang_vnd"))

    safety_buffer_vnd = int(round(max((14.0 / 30.0) * opex_month_vnd, 30_000_000.0), -3))
    e_safe = ledger.add(
        "muc_an_toan_vnd",
        safety_buffer_vnd,
        "VND",
        f"round(max(14/30 * {opex_month_vnd:,.0f}, 30,000,000), -3)",
        "working_capital_cases.chi_phi_van_hanh_thang_vnd",
    )

    rows_sorted = sorted(weekly_rows, key=lambda r: _to_int(r.get("tuan")))
    b_prev = opening_vnd
    series: List[Dict[str, Any]] = []

    min_bal_26: Optional[int] = None
    min_week_26: Optional[int] = None
    min_bal_13: Optional[int] = None
    min_week_13: Optional[int] = None

    first_neg_week: Optional[int] = None
    first_below_safety_week: Optional[int] = None

    for r in rows_sorted:
        week = _to_int(r.get("tuan"))
        inflow = _to_int(r.get("thu_ky_vong_vnd"))
        outflow = _to_int(r.get("chi_ky_vong_vnd"))
        b_curr = b_prev + inflow - outflow

        if first_neg_week is None and b_curr < 0:
            first_neg_week = week
        if first_below_safety_week is None and b_curr < safety_buffer_vnd:
            first_below_safety_week = week

        if min_bal_26 is None or b_curr < min_bal_26:
            min_bal_26 = b_curr
            min_week_26 = week

        if week <= 13 and (min_bal_13 is None or b_curr < min_bal_13):
            min_bal_13 = b_curr
            min_week_13 = week

        series.append({
            "tuan": week,
            "cua_so": r.get("cua_so", "13_tuan_dau" if week <= 13 else "tuan_14_den_26"),
            "ngay_bat_dau": r.get("ngay_bat_dau", ""),
            "so_du_dau_vnd": b_prev,
            "thu_ky_vong_vnd": inflow,
            "chi_ky_vong_vnd": outflow,
            "so_du_cuoi_vnd": b_curr,
            "chenh_lech_so_voi_muc_an_toan_vnd": b_curr - safety_buffer_vnd,
        })
        b_prev = b_curr

    min_bal_26 = min_bal_26 if min_bal_26 is not None else opening_vnd
    min_bal_13 = min_bal_13 if min_bal_13 is not None else opening_vnd

    factual_deficit_26_vnd = max(0, -min_bal_26)
    raw_need_26 = max(0.0, float(safety_buffer_vnd - min_bal_26))
    need_26_vnd = int(math.ceil(raw_need_26 / 1_000_000.0) * 1_000_000)
    buffer_component_vnd = max(0, need_26_vnd - factual_deficit_26_vnd)

    raw_need_13 = max(0.0, float(safety_buffer_vnd - min_bal_13))
    need_13_vnd = int(math.ceil(raw_need_13 / 1_000_000.0) * 1_000_000)

    e_min = ledger.add(
        "so_du_thap_nhat_26_tuan_vnd",
        min_bal_26,
        "VND",
        f"min(B(1)..B(26)) đạt đáy tại tuần {min_week_26}",
        "weekly_cashflow_forecast (tuan 1..26)",
    )
    e_deficit = ledger.add(
        "thieu_hut_thuc_te_vnd",
        factual_deficit_26_vnd,
        "VND",
        f"max(0, -({min_bal_26:,.0f}))",
        "weekly_cashflow_forecast (tuan 1..26)",
    )
    e_need = ledger.add(
        "nhu_cau_von_26_tuan_vnd",
        need_26_vnd,
        "VND",
        f"ceil_million(max(0, {safety_buffer_vnd:,.0f} - ({min_bal_26:,.0f})))",
        "Mức an toàn và đáy dòng tiền 26 tuần",
    )

    shortfall_only_in_w14_26 = (need_13_vnd == 0 and need_26_vnd > 0)
    window_warning = (
        f"Trong 13 tuần điều hành đầu không thiếu hụt (đáy tuần {min_week_13}: {min_bal_13:,.0f} VND). "
        f"Thiếu hụt chỉ phát sinh ở tuần 14–26 (đáy tuần {min_week_26}: {min_bal_26:,.0f} VND) — "
        "doanh nghiệp có thời gian chuẩn bị hồ sơ hoặc tái cân đối thu chi trước khi giải ngân."
        if shortfall_only_in_w14_26
        else None
    )

    return {
        "tien_kha_dung_vnd": opening_vnd,
        "muc_an_toan_vnd": safety_buffer_vnd,
        "so_du_thap_nhat_vnd": min_bal_26,
        "tuan_so_du_thap_nhat": min_week_26,
        "thieu_hut_thuc_te_vnd": factual_deficit_26_vnd,
        "phan_dem_an_toan_trong_nhu_cau_vnd": buffer_component_vnd,
        "tuan_am_dau_tien": first_neg_week,
        "tuan_duoi_muc_an_toan_dau_tien": first_below_safety_week,
        "nhu_cau_von_26_tuan_vnd": need_26_vnd,
        "so_du_thap_nhat_13_tuan_vnd": min_bal_13,
        "tuan_so_du_thap_nhat_13_tuan": min_week_13,
        "nhu_cau_von_13_tuan_vnd": need_13_vnd,
        "thieu_hut_chi_o_tuan_14_den_26": shortfall_only_in_w14_26,
        "canh_bao_cua_so_thieu_hut": window_warning,
        "series": series,
        "evidence": {
            "muc_an_toan_vnd": e_safe,
            "so_du_thap_nhat_vnd": e_min,
            "thieu_hut_thuc_te_vnd": e_deficit,
            "nhu_cau_von_26_tuan_vnd": e_need,
        },
    }


# ==============================================================================
# 3. XÉT 10 ĐIỀU KIỆN PHỤ LỤC A (KHỚP PRACTICE_T1_ELIGIBILITY.CSV)
# ==============================================================================
HARD_COLLATERAL_TYPES = {"bat_dong_san", "may_moc", "so_tiet_kiem"}
INVENTORY_OR_HARD_TYPES = HARD_COLLATERAL_TYPES | {"hang_ton_kho", "hang_ton"}
AGRI_OR_HARD_TYPES = HARD_COLLATERAL_TYPES | {"dat_nong_nghiep", "kho_nong_san", "tai_san_nong_nghiep"}


def get_products_in_scope(case: Dict[str, Any], products: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Lọc danh mục sản phẩm theo pham_vi_tu_van ('thi_truong' vs 'chi_vpbank')."""
    scope = str(case["pham_vi_tu_van"]).strip()
    if scope == "thi_truong":
        return [p for p in products if str(p["pham_vi"]).strip() == "thi_truong"]
    if scope == "chi_vpbank":
        return [p for p in products if str(p["nha_cung_cap"]).strip() == "VPBank"]
    return list(products)


def check_appendix_a_eligibility(
    case: Dict[str, Any],
    product: Dict[str, Any],
) -> Tuple[int, str]:
    """
    Xét đúng thứ tự 10 điều kiện ràng buộc ở Phụ lục A (trả về (phu_hop, ly_do)).
    Đã bổ sung kiểm tra nguồn han_muc_hien_huu và sửa fallback rỗng cho ma_nganh.
    """
    ma_sp = str(product["ma_san_pham"]).strip()
    loai_hinh = str(case["loai_hinh"]).strip()
    doi_tuong_sp = str(product["doi_tuong"]).strip()

    # 1. Đối tượng khách hàng (phân khúc DN vs hộ kinh doanh)
    if doi_tuong_sp == "ho_kinh_doanh" and loai_hinh != "Hộ kinh doanh":
        return 0, "Sản phẩm chỉ dành cho hộ kinh doanh"
    if doi_tuong_sp == "doanh_nghiep" and loai_hinh == "Hộ kinh doanh":
        return 0, "Sản phẩm chỉ dành cho doanh nghiệp"

    nguon = str(product.get("nguon_tai_san", "")).strip()
    san_cho_ve = _to_float(case.get("doanh_thu_san_cho_ve_vnd", 0))

    # 2. Nợ quá hạn, ngoại lệ doanh thu sàn TMĐT bị giữ (ưu tiên trước CIC theo practice_set) & nhóm nợ CIC
    if _to_int(case.get("no_qua_han", 0)) == 1:
        return 0, "Đang có nợ quá hạn - kênh không nhận hồ sơ mới"

    if nguon == "tin_chap" and san_cho_ve > 0:
        return 0, "Doanh thu sàn đang bị giữ nên dùng kênh ứng doanh thu sàn, không dùng tín chấp chung"

    cic_nhom = _to_int(case.get("nhom_no_cic", 1), default=1)
    cic_toi_da = _to_int(product.get("cic_toi_da", 1), default=1)
    if cic_nhom > cic_toi_da:
        return 0, f"Nhóm nợ CIC {cic_nhom} vượt trần {cic_toi_da}"

    # 3. Thời gian hoạt động (tháng / năm)
    so_thang = _to_int(case.get("so_thang_hoat_dong", 0))
    min_thang = max(
        _to_int(product.get("so_thang_hoat_dong_toi_thieu", 0)),
        _to_int(product.get("so_nam_hoat_dong_toi_thieu", 0)) * 12,
    )
    if so_thang < min_thang:
        return 0, "Chưa đủ số tháng hoạt động"

    # 4. Doanh thu 12 tháng tối thiểu
    doanh_thu = _to_float(case.get("doanh_thu_12_thang_vnd", 0))
    min_doanh_thu = _to_float(product.get("doanh_thu_toi_thieu_vnd", 0))
    if doanh_thu < min_doanh_thu:
        return 0, "Doanh thu 12 tháng dưới mức tối thiểu"

    # 5. Ngành nghề áp dụng (so sánh bằng ma_nganh, fallback sang nganh nếu ma_nganh rỗng)
    nganh_ap_dung = str(product.get("nganh_ap_dung", "all")).strip()
    if nganh_ap_dung != "all":
        allowed_nganh = [x.strip() for x in nganh_ap_dung.split("|") if x.strip()]
        ma_nganh = str(case.get("ma_nganh") or case.get("nganh") or "").strip()
        if ma_nganh not in allowed_nganh:
            return 0, "Sản phẩm không áp dụng cho ngành này"

    # 6. Điều kiện đặc thù P-VPB-OD-HDDT và P-VPB-LIMIT
    if ma_sp == "P-VPB-OD-HDDT" and _to_int(case.get("co_hoa_don_dien_tu", 0)) == 0:
        return 0, "Chưa dùng hóa đơn điện tử"
    if ma_sp == "P-VPB-LIMIT" and str(case.get("ngan_hang_chinh", "")).strip() != "VPBank":
        return 0, "Ngân hàng giao dịch chính không phải VPBank"

    # 7. Chương trình tài trợ chuỗi cung ứng (SCF)
    if (
        _to_int(product.get("yeu_cau_chuong_trinh_scf", 0)) == 1
        and _to_int(case.get("co_chuong_trinh_chuoi", 0)) == 0
    ):
        return 0, "Người mua chưa mở chương trình tài trợ chuỗi"

    # 8. Tài sản bảo đảm (bao gồm kho_nong_san)
    yeu_cau_tsbd = str(product.get("yeu_cau_tsbd", "khong")).strip()
    loai_tsbd = str(case.get("loai_tsbd", "khong")).strip()
    gia_tri_tsbd = _to_float(case.get("gia_tri_tsbd_vnd", 0))

    has_hard = (loai_tsbd in HARD_COLLATERAL_TYPES) and (gia_tri_tsbd > 0)
    has_inv_or_hard = (loai_tsbd in INVENTORY_OR_HARD_TYPES) and (gia_tri_tsbd > 0)
    has_agri_or_hard = (loai_tsbd in AGRI_OR_HARD_TYPES) and (gia_tri_tsbd > 0)

    if yeu_cau_tsbd == "cung" and not has_hard:
        return 0, "Thiếu tài sản bảo đảm cứng"
    if yeu_cau_tsbd == "hang_ton" and not has_inv_or_hard:
        return 0, "Không có hàng tồn hoặc tài sản mà sản phẩm nhận"
    if yeu_cau_tsbd == "dat_nong_nghiep" and not has_agri_or_hard:
        return 0, "Thiếu tài sản bảo đảm nông nghiệp"

    # 9. Nguồn tài trợ

    if nguon == "han_muc_hien_huu" and _to_float(case.get("han_muc_chua_dung_vnd", 0)) <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "khoan_phai_thu" and _to_float(case.get("cong_no_xac_nhan_vnd", 0)) <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "don_hang" and _to_float(case.get("chi_phi_don_hang_vnd", 0)) <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "chung_tu_xuat" and (
        _to_int(case.get("co_bo_chung_tu_xuat", 0)) == 0
        or _to_float(case.get("chung_tu_xuat_vnd", 0)) <= 0
    ):
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "san_tmdt" and san_cho_ve <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"

    # 10. Điều kiện riêng của P-VPB-REV (tín chấp chỉ khi CIC 1 & DT >= 20 tỷ; ngược lại phải có TSBĐ)
    if ma_sp == "P-VPB-REV":
        unsecured_ok = (cic_nhom == 1) and (doanh_thu >= 20_000_000_000)
        if not (has_inv_or_hard or unsecured_ok):
            return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"

    return 1, "Đạt điều kiện hồ sơ"


# ==============================================================================
# 4. ĐỊNH LƯỢNG HẠN MỨC, CHI PHÍ THỰC DÙNG, ĐIỂM XẾP HẠNG & PHI TÍN DỤNG
# ==============================================================================
NHOM_TO_DECISION = {
    "han_muc_san_co": "su_dung_han_muc_san_co",
    "thau_chi": "thau_chi",
    "vay_von_luu_dong": "vay_von_luu_dong",
    "bao_thanh_toan": "bao_thanh_toan",
    "tai_tro_don_hang": "tai_tro_don_hang",
    "tai_tro_chuoi": "tai_tro_chuoi_cung_ung",
    "xuat_khau": "chiet_khau_chung_tu_xuat_khau",
    "tmdt": "ung_von_san_tmdt",
    "fintech": "vay_nong_fintech",
    "nong_nghiep": "vay_thoi_vu_nong_nghiep",
}


def _parse_date(date_str: str) -> Optional[datetime]:
    s = str(date_str or "").strip()
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(s[:10], fmt)
        except ValueError:
            continue
    return None


def _estimate_usage_days(
    case: Dict[str, Any],
    product: Dict[str, Any],
    cf: Dict[str, Any],
    sales_orders: List[Dict[str, Any]],
    receivables: List[Dict[str, Any]],
) -> int:
    eval_dt = _parse_date(case.get("ngay_danh_gia", "2026-12-03")) or datetime(2026, 12, 3)
    disburse_days = _to_int(product.get("so_ngay_giai_ngan", 1), default=1)
    nguon = str(product.get("nguon_tai_san", "")).strip()

    trough_w = cf["tuan_so_du_thap_nhat"] or 1
    safe_vnd = cf["muc_an_toan_vnd"]
    recovery_w = 26
    for row in cf["series"]:
        if row["tuan"] > trough_w and row["so_du_cuoi_vnd"] >= safe_vnd:
            recovery_w = row["tuan"]
            break
    start_w = cf["tuan_duoi_muc_an_toan_dau_tien"] or 1
    cf_recovery_days = max(7, (recovery_w - start_w + 1) * 7)

    if nguon == "nong_san":
        harvest_dt = _parse_date(case.get("ngay_thu_vu_du_kien", ""))
        if harvest_dt:
            return max(7, (harvest_dt - eval_dt).days - disburse_days)

    if nguon == "don_hang" and sales_orders:
        dates = [_parse_date(o.get("ngay_thu_tien_du_kien", "")) for o in sales_orders]
        valid = [d for d in dates if d is not None]
        if valid:
            return max(7, (max(valid) - eval_dt).days - disburse_days)

    if nguon == "khoan_phai_thu" and receivables:
        open_ar = [r for r in receivables if str(r.get("trang_thai", "")).strip() != "da_thu"]
        dates = [_parse_date(r.get("han_thanh_toan", "")) for r in open_ar]
        valid = [d for d in dates if d is not None]
        if valid:
            return max(7, (max(valid) - eval_dt).days - disburse_days)

    return cf_recovery_days


def _compute_interest_rate(case: Dict[str, Any], product: Dict[str, Any]) -> float:
    ma_sp = str(product["ma_san_pham"]).strip()
    if ma_sp in {"P-EXIST", "P-VPB-LIMIT"}:
        return round(_to_float(case.get("lai_suat_han_muc_hien_huu", 0.0)), 4)

    r_min = _to_float(product.get("lai_suat_nam_toi_thieu", 0.0))
    r_max = _to_float(product.get("lai_suat_nam_toi_da", r_min))
    if abs(r_max - r_min) < 1e-9:
        return round(r_min, 4)

    cic = _to_int(case.get("nhom_no_cic", 1), default=1)
    cic_coef = {1: 0.15, 2: 0.55, 3: 0.85}.get(cic, 1.0)
    years = _to_float(case.get("so_nam_hoat_dong", -1.0), default=-1.0)
    if years < 0:
        years = _to_float(case.get("so_thang_hoat_dong", 0.0)) / 12.0
    age_addon = 0.10 if years < 3.0 else 0.0
    coef = min(1.0, cic_coef + age_addon)
    return round(r_min + coef * (r_max - r_min), 4)


def _get_source_cap(case: Dict[str, Any], product: Dict[str, Any]) -> Tuple[float, float]:
    """Trả về (trần_sản_phẩm_vnd, giá_trị_nguồn_vnd) trước khi nhân tỷ lệ ứng trước."""
    ma_sp = str(product["ma_san_pham"]).strip()
    nguon = str(product.get("nguon_tai_san", "")).strip()
    prod_cap = _to_float(product.get("han_muc_toi_da_vnd", 0))

    loai_tsbd = str(case.get("loai_tsbd", "khong")).strip()
    gia_tri_tsbd = _to_float(case.get("gia_tri_tsbd_vnd", 0))
    has_inv_or_hard = (loai_tsbd in INVENTORY_OR_HARD_TYPES) and (gia_tri_tsbd > 0)

    if nguon == "han_muc_hien_huu":
        unused = _to_float(case.get("han_muc_chua_dung_vnd", 0))
        return unused, unused

    if ma_sp == "P-VPB-REV":
        effective_cap = 8_000_000_000.0 if has_inv_or_hard else 2_000_000_000.0
        source_val = gia_tri_tsbd if has_inv_or_hard else effective_cap
        return effective_cap, source_val

    if nguon in {"tsbd_cung", "hang_ton_hoac_tsbd", "nong_san"}:
        return prod_cap, gia_tri_tsbd
    if nguon == "khoan_phai_thu":
        return prod_cap, _to_float(case.get("cong_no_xac_nhan_vnd", 0))
    if nguon == "don_hang":
        return prod_cap, _to_float(case.get("chi_phi_don_hang_vnd", 0))
    if nguon == "chung_tu_xuat":
        return prod_cap, _to_float(case.get("chung_tu_xuat_vnd", 0))
    if nguon == "san_tmdt":
        return prod_cap, _to_float(case.get("doanh_thu_san_cho_ve_vnd", 0))
    if nguon == "chuoi_cung_ung":
        scf_base = (
            _to_float(case.get("cong_no_xac_nhan_vnd", 0))
            or _to_float(case.get("chi_phi_don_hang_vnd", 0))
            or prod_cap
        )
        return prod_cap, scf_base

    return prod_cap, prod_cap


def evaluate_credit_product(
    case: Dict[str, Any],
    product: Dict[str, Any],
    cf: Dict[str, Any],
    sales_orders: List[Dict[str, Any]],
    receivables: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> Dict[str, Any]:
    """Đánh giá đầy đủ một sản phẩm đạt Phụ lục A theo recommendation-logic.md."""
    need_vnd = cf["nhu_cau_von_26_tuan_vnd"]
    ma_sp = str(product["ma_san_pham"]).strip()

    if need_vnd <= 0:
        return {
            "eligible_for_funding": False,
            "reject_reason": "Không phát sinh thiếu hụt trong cửa sổ dự báo",
        }

    cap_vnd, source_vnd = _get_source_cap(case, product)
    advance_ratio = _to_float(product.get("ty_le_ung_truoc", 1.0), default=1.0)
    amount_vnd = int(round(min(float(need_vnd), cap_vnd, source_vnd * advance_ratio)))

    if amount_vnd < 50_000_000:
        return {
            "eligible_for_funding": False,
            "reject_reason": "Số tiền có thể tài trợ dưới 50 triệu",
        }

    usage_days = _estimate_usage_days(case, product, cf, sales_orders, receivables)
    max_tenor_days = _to_int(product.get("ky_han_toi_da_ngay", 365), default=365)
    if usage_days > 1.5 * max_tenor_days:
        return {
            "eligible_for_funding": False,
            "reject_reason": "Số ngày dùng vốn vượt 1,5 lần kỳ hạn tối đa",
        }

    rate_year = _compute_interest_rate(case, product)
    fee_pct = _to_float(product.get("phi_khoan_vay_pct", 0.0))
    cost_vnd = int(round(amount_vnd * (rate_year * (usage_days / 365.0) + fee_pct)))
    effective_apr = round((cost_vnd / max(amount_vnd, 1)) * (365.0 / max(usage_days, 1)), 4)

    coverage_ratio = min(1.0, amount_vnd / float(need_vnd))
    cost_score = max(0.0, min(1.0, (0.10 - (cost_vnd / float(amount_vnd))) / 0.10))

    eval_dt = _parse_date(case.get("ngay_danh_gia", "2026-12-03")) or datetime(2026, 12, 3)
    crit_dt = _parse_date(case.get("ngay_chi_trong_yeu", ""))
    days_to_crit = (crit_dt - eval_dt).days if crit_dt else 7
    if cf["tuan_am_dau_tien"] == 1:
        days_to_crit = min(days_to_crit, 4)

    self_buffer_days = _to_int(case.get("so_ngay_co_the_tu_xoay", 0))
    disburse_days = _to_int(product.get("so_ngay_giai_ngan", 1), default=1)
    is_timely = disburse_days <= (days_to_crit + self_buffer_days)
    timely_score = 1.0 if is_timely else 0.15
    tenor_score = 1.0 if usage_days <= max_tenor_days else 0.5

    urgent_mode = (days_to_crit <= 4) and (self_buffer_days == 0)
    if urgent_mode:
        raw_score = 100.0 * (
            0.30 * coverage_ratio + 0.16 * cost_score + 0.40 * timely_score + 0.14 * tenor_score
        )
    else:
        raw_score = 100.0 * (
            0.34 * coverage_ratio + 0.36 * cost_score + 0.16 * timely_score + 0.14 * tenor_score
        )

    tenor_penalty = 25.0 if usage_days > 1.25 * max_tenor_days else 0.0
    final_score = round(max(0.0, raw_score - tenor_penalty), 2)
    co_so = str(product.get("co_so_lai_suat", "minh_hoa")).strip()

    e_amt = ledger.add(
        f"so_tien_{ma_sp}",
        amount_vnd,
        "VND",
        f"min(nhu_cau={need_vnd:,.0f}, tran={cap_vnd:,.0f}, nguon={source_vnd:,.0f} * {advance_ratio})",
        f"financing_products.{ma_sp} & working_capital_cases",
    )
    e_cost = ledger.add(
        f"chi_phi_{ma_sp}",
        cost_vnd,
        "VND",
        f"{amount_vnd:,.0f} * ({rate_year:.4f} * {usage_days}/365 + {fee_pct:.4f})",
        f"financing_products.{ma_sp} (co_so_lai_suat={co_so})",
    )

    return {
        "eligible_for_funding": True,
        "loai_phuong_an": "tin_dung",
        "ma_san_pham": ma_sp,
        "ten_san_pham": product["ten_san_pham"],
        "nha_cung_cap": product["nha_cung_cap"],
        "nhom": product["nhom"],
        "pham_vi": product["pham_vi"],
        "co_so_lai_suat": co_so,
        "ghi_chu_lai_suat": get_rate_basis_note(co_so),
        "nguon_tai_san": str(product.get("nguon_tai_san", "")).strip(),
        "so_tien_de_xuat_vnd": amount_vnd,
        "ty_le_dap_ung": round(coverage_ratio, 4),
        "lai_suat_nam": rate_year,
        "phi_khoan_vay_pct": fee_pct,
        "so_ngay_dung_von": usage_days,
        "ky_han_toi_da_ngay": max_tenor_days,
        "so_ngay_giai_ngan": disburse_days,
        "kip_tien_do": is_timely,
        "chi_phi_uoc_tinh_vnd": cost_vnd,
        "lai_suat_quy_doi_nam": effective_apr,
        "diem": final_score,
        "evidence": {
            "so_tien_de_xuat_vnd": e_amt,
            "chi_phi_uoc_tinh_vnd": e_cost,
        },
    }


def _row_remaining_vnd(row: Dict[str, Any]) -> float:
    """Đọc chuẩn cột con_lai_vnd (có fallback con_lai cho dữ liệu cũ nếu thiếu)."""
    val = row.get("con_lai_vnd")
    if val is None or str(val).strip() == "":
        val = row.get("con_lai", 0)
    return max(0.0, _to_float(val, 0.0))


def build_non_credit_options(
    case: Dict[str, Any],
    cf: Dict[str, Any],
    receivables: List[Dict[str, Any]],
    payables: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> List[Dict[str, Any]]:
    """
    Xây dựng & định lượng chi phí phương án phi tín dụng để đặt lên cùng bàn cân:
    1. Chiết khấu khuyến khích khách mua trả sớm (thu hồi công nợ nhanh)
    2. Giãn thời hạn thanh toán nhà cung cấp (bỏ chiết khấu thanh toán sớm)
    """
    need_vnd = cf["nhu_cau_von_26_tuan_vnd"]
    if need_vnd <= 0:
        return []

    options: List[Dict[str, Any]] = []

    open_ar = [r for r in receivables if str(r.get("trang_thai", "")).strip() != "da_thu"]
    total_ar = (
        sum(_row_remaining_vnd(r) for r in open_ar)
        if open_ar
        else _to_float(case.get("cong_no_xac_nhan_vnd", 0))
    )
    if total_ar > 0:
        covered = int(min(float(need_vnd), total_ar))
        discount_rate = 0.015  # 1.5% chiết khấu trả sớm 30 ngày
        days_saved = 30
        cost_vnd = int(round(covered * discount_rate))
        apr = round((discount_rate / (1.0 - discount_rate)) * (365.0 / days_saved), 4)
        e_id = ledger.add(
            "chi_phi_phi_tin_dung_thu_no_som",
            cost_vnd,
            "VND",
            f"min(nhu_cau={need_vnd:,.0f}, AR_con_lai_vnd={total_ar:,.0f}) * 1.5% (thu sớm {days_saved} ngày)",
            "accounts_receivable.con_lai_vnd (trang_thai != da_thu)",
        )
        options.append({
            "loai_phuong_an": "phi_tin_dung",
            "ma_san_pham": "PHI-TD-THU-NO-SOM",
            "ten_san_pham": "Chiết khấu 1,5% khuyến khích khách hàng thanh toán sớm 30 ngày",
            "nha_cung_cap": "Nội bộ doanh nghiệp (Quản trị công nợ phải thu)",
            "nhom": "phi_tin_dung",
            "tong_du_no_kha_dung_vnd": int(round(total_ar)),
            "so_tien_de_xuat_vnd": covered,
            "ty_le_dap_ung": round(covered / float(need_vnd), 4),
            "so_ngay_dung_von": days_saved,
            "so_ngay_giai_ngan": 3,
            "chi_phi_uoc_tinh_vnd": cost_vnd,
            "lai_suat_quy_doi_nam": apr,
            "evidence": {"chi_phi_uoc_tinh_vnd": e_id},
        })

    open_ap = [p for p in payables if str(p.get("trang_thai", "")).strip() != "da_tra"]
    total_ap = sum(_row_remaining_vnd(p) for p in open_ap)
    if total_ap > 0:
        covered = int(min(float(need_vnd), total_ap))
        forfeit_disc = 0.02  # Bỏ chiết khấu 2% để giãn thanh toán thêm 20 ngày
        extra_days = 20
        cost_vnd = int(round(covered * forfeit_disc))
        apr = round((forfeit_disc / (1.0 - forfeit_disc)) * (365.0 / extra_days), 4)
        e_id = ledger.add(
            "chi_phi_phi_tin_dung_gian_no_ncc",
            cost_vnd,
            "VND",
            f"min(nhu_cau={need_vnd:,.0f}, AP_con_lai_vnd={total_ap:,.0f}) * 2.0% (giãn {extra_days} ngày)",
            "accounts_payable.con_lai_vnd (trang_thai != da_tra)",
        )
        options.append({
            "loai_phuong_an": "phi_tin_dung",
            "ma_san_pham": "PHI-TD-GIAN-NO-NCC",
            "ten_san_pham": "Thương lượng giãn thanh toán nhà cung cấp thêm 20 ngày (bỏ chiết khấu 2%)",
            "nha_cung_cap": "Nội bộ doanh nghiệp (Thương lượng nhà cung cấp)",
            "nhom": "phi_tin_dung",
            "tong_du_no_kha_dung_vnd": int(round(total_ap)),
            "so_tien_de_xuat_vnd": covered,
            "ty_le_dap_ung": round(covered / float(need_vnd), 4),
            "so_ngay_dung_von": extra_days,
            "so_ngay_giai_ngan": 1,
            "chi_phi_uoc_tinh_vnd": cost_vnd,
            "lai_suat_quy_doi_nam": apr,
            "evidence": {"chi_phi_uoc_tinh_vnd": e_id},
        })

    return options


# ==============================================================================
# 4B. LỢI ÍCH RÒNG, GỢI Ý KẾT HỢP 2 SẢN PHẨM & CHECKLIST GIẤY TỜ CÒN THIẾU
# ==============================================================================
def compute_net_benefit(
    case: Dict[str, Any],
    recommended_credit: Optional[Dict[str, Any]],
    sales_orders: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> Optional[Dict[str, Any]]:
    """
    Tính lợi ích ròng theo business-context.md:
    - doanh_thu_bao_toan_vnd: doanh thu gắn với đơn hàng/khoản chi sẽ mất nếu thiếu tiền
    - loi_nhuan_gop_bao_toan_vnd = doanh_thu_bao_toan_vnd * loi_nhuan_gop_pct
    - chi_phi_von_tham_chieu_vnd = chi phí lãi + phí của phương án được chọn
    - loi_ich_rong_tham_chieu_vnd = loi_nhuan_gop_bao_toan_vnd - chi_phi_von_tham_chieu_vnd
    """
    if recommended_credit is None:
        return None

    gross_margin = _to_float(case.get("loi_nhuan_gop_pct", 0.0))
    order_rev = 0.0
    if sales_orders:
        for o in sales_orders:
            for col in ("gia_tri_hop_dong_vnd", "gia_tri_don_hang_vnd", "doanh_thu_don_hang_vnd", "doanh_thu_du_kien_vnd"):
                if col in o and str(o.get(col, "")).strip() != "":
                    order_rev += _to_float(o.get(col))
                    break

    basis_note = "Tổng giá trị hợp đồng/đơn hàng đã ký trong sales_orders"
    if order_rev <= 0:
        cost_basis = _to_float(case.get("chi_phi_don_hang_vnd", 0.0))
        if cost_basis > 0 and gross_margin < 1.0:
            order_rev = cost_basis / max(1.0 - gross_margin, 0.05)
            basis_note = "Quy đổi từ chi_phi_don_hang_vnd / (1 - loi_nhuan_gop_pct)"
        else:
            # Dùng chính số tiền tài trợ / (1 - biên gộp) như ước tính thận trọng nếu có biên gộp dương
            order_rev = _to_float(recommended_credit["so_tien_de_xuat_vnd"]) / max(1.0 - gross_margin, 0.05)
            basis_note = "Ước tính thận trọng từ số tiền tài trợ / (1 - loi_nhuan_gop_pct)"

    preserved_gp = int(round(order_rev * gross_margin))
    funding_cost = int(recommended_credit["chi_phi_uoc_tinh_vnd"])
    net_benefit = preserved_gp - funding_cost

    e_gp = ledger.add(
        "loi_nhuan_gop_bao_toan_vnd",
        preserved_gp,
        "VND",
        f"{order_rev:,.0f} * {gross_margin:.4f}",
        basis_note,
    )
    e_net = ledger.add(
        "loi_ich_rong_tham_chieu_vnd",
        net_benefit,
        "VND",
        f"{preserved_gp:,.0f} - {funding_cost:,.0f}",
        f"Lợi nhuận gộp bảo toàn trừ chi phí vốn {recommended_credit['ma_san_pham']}",
    )

    return {
        "doanh_thu_bao_toan_vnd": int(round(order_rev)),
        "co_so_doanh_thu_bao_toan": basis_note,
        "bien_loi_nhuan_gop_pct": round(gross_margin * 100.0, 2),
        "loi_nhuan_gop_bao_toan_vnd": preserved_gp,
        "chi_phi_von_tham_chieu_vnd": funding_cost,
        "loi_ich_rong_tham_chieu_vnd": net_benefit,
        "ma_san_pham_tham_chieu": recommended_credit["ma_san_pham"],
        "evidence": {
            "loi_nhuan_gop_bao_toan_vnd": e_gp,
            "loi_ich_rong_tham_chieu_vnd": e_net,
        },
    }


def suggest_combo_funding(
    need_vnd: int,
    ranked_credit: List[Dict[str, Any]],
    recommended_credit: Optional[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> Optional[Dict[str, Any]]:
    """
    Gợi ý kết hợp 2 sản phẩm khi:
    - Kênh top 1 chưa phủ đủ 100% nhu cầu, HOẶC
    - Có một kênh khác chi phí/VND rẻ hơn nhưng bị giới hạn trần, ghép với kênh top 1 sẽ giảm tổng chi phí.
    Không trùng lặp cùng mã sản phẩm và tránh ghép 2 kênh dùng chung 1 nguồn tài sản.
    """
    if need_vnd <= 0 or len(ranked_credit) < 2 or recommended_credit is None:
        return None

    def unit_cost(p: Dict[str, Any]) -> float:
        return p["chi_phi_uoc_tinh_vnd"] / max(p["so_tien_de_xuat_vnd"], 1)

    best_combo: Optional[Dict[str, Any]] = None
    best_cost = recommended_credit["chi_phi_uoc_tinh_vnd"]
    top_cov = recommended_credit["so_tien_de_xuat_vnd"]

    by_unit_cost = sorted(ranked_credit, key=lambda p: (unit_cost(p), p["so_ngay_giai_ngan"]))
    for i in range(len(by_unit_cost)):
        p1 = by_unit_cost[i]
        for j in range(len(by_unit_cost)):
            if i == j:
                continue
            p2 = by_unit_cost[j]
            # Tránh cộng đôi cùng 1 nguồn tài sản hạn chế (trừ tín chấp / dòng tiền chung)
            src1, src2 = p1.get("nguon_tai_san", ""), p2.get("nguon_tai_san", "")
            if src1 and src1 == src2 and src1 not in {"tin_chap", "dong_tien"}:
                continue

            amt1 = min(p1["so_tien_de_xuat_vnd"], need_vnd)
            rem = need_vnd - amt1
            if rem < 50_000_000:
                continue
            amt2 = min(p2["so_tien_de_xuat_vnd"], rem)
            if amt2 < 50_000_000:
                continue

            total_amt = amt1 + amt2
            # Chỉ giữ combo nếu phủ tốt hơn top 1 hoặc rẻ hơn khi cùng phủ đủ nhu cầu
            cost1 = int(round(p1["chi_phi_uoc_tinh_vnd"] * (amt1 / max(p1["so_tien_de_xuat_vnd"], 1))))
            cost2 = int(round(p2["chi_phi_uoc_tinh_vnd"] * (amt2 / max(p2["so_tien_de_xuat_vnd"], 1))))
            total_cost = cost1 + cost2

            improves_coverage = (top_cov < need_vnd) and (total_amt > top_cov)
            cheaper_same_cov = (total_amt >= need_vnd) and (top_cov >= need_vnd) and (total_cost < best_cost)

            if improves_coverage or cheaper_same_cov:
                if best_combo is None or (
                    total_amt > best_combo["tong_so_tien_vnd"]
                    or (total_amt == best_combo["tong_so_tien_vnd"] and total_cost < best_combo["tong_chi_phi_uoc_tinh_vnd"])
                ):
                    best_cost = total_cost
                    e_combo = ledger.add(
                        "goi_y_ket_hop_chi_phi",
                        total_cost,
                        "VND",
                        f"{p1['ma_san_pham']} ({amt1:,.0f} VND -> {cost1:,.0f} VND) + {p2['ma_san_pham']} ({amt2:,.0f} VND -> {cost2:,.0f} VND)",
                        "Gợi ý phối hợp 2 kênh khác nguồn tài sản",
                    )
                    best_combo = {
                        "ly_do_goi_y": "Mở rộng tỷ lệ phủ nhu cầu vốn" if improves_coverage else "Tối ưu tổng chi phí vốn thấp hơn phương án đơn lẻ",
                        "kenh_1": {
                            "ma_san_pham": p1["ma_san_pham"],
                            "ten_san_pham": p1["ten_san_pham"],
                            "so_tien_vnd": amt1,
                            "chi_phi_uoc_tinh_vnd": cost1,
                        },
                        "kenh_2": {
                            "ma_san_pham": p2["ma_san_pham"],
                            "ten_san_pham": p2["ten_san_pham"],
                            "so_tien_vnd": amt2,
                            "chi_phi_uoc_tinh_vnd": cost2,
                        },
                        "tong_so_tien_vnd": total_amt,
                        "ty_le_dap_ung": round(min(1.0, total_amt / float(need_vnd)), 4),
                        "tong_chi_phi_uoc_tinh_vnd": total_cost,
                        "chenh_lech_chi_phi_so_voi_top1_vnd": total_cost - recommended_credit["chi_phi_uoc_tinh_vnd"],
                        "evidence": {"tong_chi_phi_uoc_tinh_vnd": e_combo},
                    }
    return best_combo


def build_missing_documents_checklist(credit_file_items: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Tổng hợp checklist giấy tờ chung từ credit_file_items, tách riêng mục 'thieu' và 'co_san'."""
    missing: List[Dict[str, Any]] = []
    available: List[Dict[str, Any]] = []

    for item in credit_file_items:
        status = str(item.get("trang_thai", "")).strip().lower()
        name = (
            item.get("ten_ho_so")
            or item.get("ten_giay_to")
            or item.get("hang_muc")
            or item.get("loai_giay_to")
            or item.get("mo_ta")
            or str(item.get("ma_ho_so") or item.get("item_id") or "")
        )
        entry = {
            "ten_giay_to": str(name).strip(),
            "trang_thai": status or "khong_ro",
            "bat_buoc": _to_int(item.get("bat_buoc", 1), default=1),
            "ghi_chu": str(item.get("ghi_chu", "")).strip(),
        }
        if status == "thieu":
            missing.append(entry)
        else:
            available.append(entry)

    return {
        "tong_so_muc": len(credit_file_items),
        "so_muc_thieu": len(missing),
        "so_muc_co_san": len(available),
        "giay_to_con_thieu": missing,
        "giay_to_co_san": available,
    }


# ==============================================================================
# 5. PHÂN TÍCH THIẾU HỤT CƠ CẤU, P&L 12 THÁNG, HÒA VỐN & ĐỐI SOÁT SAO KÊ
# ==============================================================================
def _reconcile_bank_statements(
    case: Dict[str, Any],
    bank_accounts: List[Dict[str, Any]],
    bank_transactions: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> Dict[str, Any]:
    """
    Tổng hợp sao kê ngân hàng chuẩn theo DATA_DICTIONARY.md:
    - Tách riêng tài khoản VND và USD (KHÔNG cộng USD trực tiếp vào VND).
    - Tách riêng bút toán 'rut_von_chu' (bút toán điều chỉnh kỹ thuật) khỏi dòng tiền kinh doanh.
    """
    vnd_account_ids = set()
    usd_account_ids = set()
    acct_avail_vnd: List[float] = []
    usd_balances: List[float] = []

    for a in bank_accounts:
        aid = str(a.get("account_id", "")).strip()
        ccy = str(a.get("loai_tien", "VND")).strip().upper() or "VND"
        bal = None
        for col in ("so_du_kha_dung_vnd", "so_du_kha_dung", "so_du_so_sach_vnd", "so_du_so_sach"):
            if col in a and str(a.get(col, "")).strip() != "":
                bal = _to_float(a.get(col))
                break
        if ccy == "VND":
            if aid:
                vnd_account_ids.add(aid)
            if bal is not None:
                acct_avail_vnd.append(bal)
        elif ccy == "USD":
            if aid:
                usd_account_ids.add(aid)
            if bal is not None:
                usd_balances.append(bal)

    total_in = 0.0
    total_out = 0.0
    owner_draw_out = 0.0
    count_success = 0
    count_non_success = 0
    count_skipped_usd = 0
    outflow_by_type: Dict[str, float] = defaultdict(float)
    inflow_by_type: Dict[str, float] = defaultdict(float)

    for tx in bank_transactions:
        aid = str(tx.get("account_id", "")).strip()
        if aid and aid in usd_account_ids:
            count_skipped_usd += 1
            continue
        status = str(tx.get("trang_thai", "")).strip()
        if status and status != "thanh_cong":
            count_non_success += 1
            continue
        count_success += 1
        amt = _to_float(tx.get("so_tien_vnd", 0))
        direction = str(tx.get("huong", "")).strip()
        tx_type = str(tx.get("loai", "khac")).strip() or "khac"
        if direction == "ghi_co":
            total_in += amt
            inflow_by_type[tx_type] += amt
        elif direction == "ghi_no":
            total_out += amt
            outflow_by_type[tx_type] += amt
            if tx_type == "rut_von_chu":
                owner_draw_out += amt

    acct_avail_sum: Optional[float] = sum(acct_avail_vnd) if acct_avail_vnd else None
    case_cash = _to_float(case.get("tien_kha_dung_vnd", 0))
    balance_diff = (acct_avail_sum - case_cash) if acct_avail_sum is not None else None
    net_flow_all = total_in - total_out
    net_flow_operating = total_in - (total_out - owner_draw_out)

    e_net = ledger.add(
        "dong_tien_rong_sao_ke_vnd",
        int(round(net_flow_all)),
        "VND",
        f"sum(ghi_co_VND={total_in:,.0f}) - sum(ghi_no_VND={total_out:,.0f})",
        "bank_transactions (VND, trang_thai = thanh_cong)",
    )
    e_net_op = ledger.add(
        "dong_tien_rong_kinh_doanh_vnd",
        int(round(net_flow_operating)),
        "VND",
        f"sum(ghi_co_VND={total_in:,.0f}) - (sum(ghi_no_VND={total_out:,.0f}) - rut_von_chu={owner_draw_out:,.0f})",
        "bank_transactions (VND, loai != rut_von_chu)",
    )

    return {
        "so_tai_khoan_vnd": len(vnd_account_ids) or (1 if acct_avail_vnd else 0),
        "so_tai_khoan_usd_tach_rieng": len(usd_account_ids),
        "tong_so_du_usd_chua_quy_doi": round(sum(usd_balances), 2) if usd_balances else 0.0,
        "so_giao_dich_thanh_cong_vnd": count_success,
        "so_giao_dich_khong_thanh_cong": count_non_success,
        "so_giao_dich_usd_da_loai_khoi_vnd": count_skipped_usd,
        "tong_ghi_co_vnd": int(round(total_in)),
        "tong_ghi_no_vnd": int(round(total_out)),
        "tong_rut_von_chu_vnd": int(round(owner_draw_out)),
        "dong_tien_rong_vnd": int(round(net_flow_all)),
        "dong_tien_rong_kinh_doanh_vnd": int(round(net_flow_operating)),
        "thu_theo_loai_vnd": {k: int(round(v)) for k, v in sorted(inflow_by_type.items(), key=lambda x: -x[1])},
        "chi_theo_loai_vnd": {k: int(round(v)) for k, v in sorted(outflow_by_type.items(), key=lambda x: -x[1])},
        "tong_so_du_tai_khoan_vnd": int(round(acct_avail_sum)) if acct_avail_sum is not None else None,
        "tien_kha_dung_ho_so_vnd": int(round(case_cash)),
        "chenh_lech_so_du_tk_vs_ho_so_vnd": int(round(balance_diff)) if balance_diff is not None else None,
        "evidence": {
            "dong_tien_rong_sao_ke_vnd": e_net,
            "dong_tien_rong_kinh_doanh_vnd": e_net_op,
        },
    }


def build_structural_deficit_analysis(
    case: Dict[str, Any],
    cf: Dict[str, Any],
    monthly_financials: List[Dict[str, Any]],
    bank_accounts: List[Dict[str, Any]],
    bank_transactions: List[Dict[str, Any]],
    receivables: List[Dict[str, Any]],
    payables: List[Dict[str, Any]],
    recurring_expenses: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> Dict[str, Any]:
    """
    Phân tích toàn diện cho hồ sơ thiếu hụt cơ cấu / EBITDA âm (ví dụ SME0007):
    - P&L 12 tháng & số tháng EBITDA âm
    - Mô phỏng đòn bẩy hòa vốn (từng đòn bẩy độc lập & kịch bản phối hợp)
    - Đối soát sao kê ngân hàng VND (tách USD và rut_von_chu)
    - Phát hiện mâu thuẫn giữa các nguồn dữ liệu
    - Danh mục 5 khuyến nghị tái cấu trúc cụ thể theo số liệu thực tế của hồ sơ
    """
    rows = sorted(monthly_financials, key=lambda r: _month_sort_key(r.get("thang")))
    rev_12m = 0.0
    cogs_12m = 0.0
    opex_12m = 0.0
    ebitda_12m = 0.0
    neg_ebitda_months = 0
    monthly_series: List[Dict[str, Any]] = []

    for r in rows:
        rev = _to_float(r.get("doanh_thu_vnd", 0))
        cogs = _to_float(r.get("gia_von_vnd", 0))
        opex = _to_float(r.get("chi_phi_van_hanh_vnd", 0))
        gp = rev - cogs
        ebitda_raw = r.get("ebitda_vnd")
        ebitda = (
            _to_float(ebitda_raw)
            if (ebitda_raw is not None and str(ebitda_raw).strip() != "")
            else (gp - opex)
        )
        rev_12m += rev
        cogs_12m += cogs
        opex_12m += opex
        ebitda_12m += ebitda
        if ebitda < 0:
            neg_ebitda_months += 1
        monthly_series.append({
            "thang": r.get("thang", ""),
            "doanh_thu_vnd": int(round(rev)),
            "gia_von_vnd": int(round(cogs)),
            "loi_nhuan_gop_vnd": int(round(gp)),
            "chi_phi_van_hanh_vnd": int(round(opex)),
            "ebitda_vnd": int(round(ebitda)),
            "bien_ln_gop_pct": round(gp / rev, 4) if rev > 0 else 0.0,
            "bien_ebitda_pct": round(ebitda / rev, 4) if rev > 0 else 0.0,
        })

    gp_12m = rev_12m - cogs_12m
    gm_pct = (gp_12m / rev_12m) if rev_12m > 0 else _to_float(case.get("loi_nhuan_gop_pct", 0))
    opex_pct = (opex_12m / rev_12m) if rev_12m > 0 else _to_float(case.get("chi_phi_van_hanh_tren_doanh_thu", 0))
    ebitda_margin_pct = (ebitda_12m / rev_12m) if rev_12m > 0 else (gm_pct - opex_pct)
    worst_month = min(monthly_series, key=lambda x: x["ebitda_vnd"]) if monthly_series else None
    best_month = max(monthly_series, key=lambda x: x["ebitda_vnd"]) if monthly_series else None

    e_ebitda = ledger.add(
        "ebitda_12_thang_vnd",
        int(round(ebitda_12m)),
        "VND",
        f"sum(monthly_financials.ebitda_vnd) qua {len(rows)} tháng (DT={rev_12m:,.0f}, GV={cogs_12m:,.0f}, OpEx={opex_12m:,.0f})",
        "monthly_financials",
    )

    gap_to_breakeven = max(0.0, -ebitda_12m)
    if gap_to_breakeven > 0:
        gm_delta_needed = (gap_to_breakeven / rev_12m) if rev_12m > 0 else None
        cogs_cut_pct = (gap_to_breakeven / cogs_12m) if cogs_12m > 0 else None
        opex_cut_pct = (gap_to_breakeven / opex_12m) if opex_12m > 0 else None
        if gm_pct > 0:
            breakeven_rev = opex_12m / gm_pct
            rev_increase_pct = ((breakeven_rev - rev_12m) / rev_12m) if rev_12m > 0 else None
            rev_lever_note = (
                f"Cần tăng doanh thu lên {breakeven_rev:,.0f} VND (+{rev_increase_pct * 100:.1f}%) nếu giữ nguyên biên LN gộp {gm_pct * 100:.2f}% và OpEx."
                if rev_increase_pct is not None
                else "Chưa đủ dữ liệu doanh thu nền."
            )
        else:
            breakeven_rev = None
            rev_increase_pct = None
            rev_lever_note = "Không thể hòa vốn bằng tăng doanh thu vì biên lợi nhuận gộp <= 0%."

        half_gap = gap_to_breakeven * 0.5
        breakeven_levers = {
            "tham_hut_ebitda_can_bu_vnd": int(round(gap_to_breakeven)),
            "don_bay_1_cai_thien_bien_gop": {
                "tang_bien_ln_gop_diem_pct": round(gm_delta_needed * 100.0, 2) if gm_delta_needed is not None else None,
                "hoac_giam_gia_von_pct": round(cogs_cut_pct * 100.0, 2) if cogs_cut_pct is not None else None,
                "so_tien_tuong_duong_vnd": int(round(gap_to_breakeven)),
            },
            "don_bay_2_cat_giam_opex": {
                "giam_chi_phi_van_hanh_vnd": int(round(gap_to_breakeven)),
                "giam_chi_phi_van_hanh_pct": round(opex_cut_pct * 100.0, 2) if opex_cut_pct is not None else None,
                "giam_binh_quan_thang_vnd": int(round(gap_to_breakeven / max(len(rows), 1))),
            },
            "don_bay_3_tang_doanh_thu": {
                "doanh_thu_hoa_von_vnd": int(round(breakeven_rev)) if breakeven_rev is not None else None,
                "tang_doanh_thu_pct": round(rev_increase_pct * 100.0, 2) if rev_increase_pct is not None else None,
                "ghi_chu": rev_lever_note,
            },
            "kich_ban_phoi_hop_50_50": {
                "giam_opex_vnd": int(round(half_gap)),
                "giam_opex_pct": round((half_gap / opex_12m) * 100.0, 2) if opex_12m > 0 else None,
                "cai_thien_bien_gop_diem_pct": round((half_gap / rev_12m) * 100.0, 2) if rev_12m > 0 else None,
                "cai_thien_gia_von_vnd": int(round(half_gap)),
            },
        }
    else:
        breakeven_levers = {
            "tham_hut_ebitda_can_bu_vnd": 0,
            "ghi_chu": "EBITDA 12 tháng không âm trong bảng monthly_financials.",
        }

    bank_rec = _reconcile_bank_statements(case, bank_accounts, bank_transactions, ledger)

    discrepancies: List[Dict[str, Any]] = []
    case_rev = _to_float(case.get("doanh_thu_12_thang_vnd", 0))
    if rows and case_rev > 0 and abs(rev_12m - case_rev) / case_rev > 0.01:
        discrepancies.append({
            "loai": "chenh_lech_doanh_thu_12_thang",
            "ho_so_vnd": int(round(case_rev)),
            "monthly_financials_vnd": int(round(rev_12m)),
            "chenh_lech_vnd": int(round(rev_12m - case_rev)),
            "can_hanh_dong": "Đối chiếu số liệu doanh thu kê khai trên hồ sơ với sổ chi tiết 12 tháng (monthly_financials).",
        })

    case_gm = _to_float(case.get("loi_nhuan_gop_pct", 0))
    if rows and rev_12m > 0 and abs(gm_pct - case_gm) > 0.005:
        discrepancies.append({
            "loai": "chenh_lech_bien_loi_nhuan_gop",
            "ho_so_pct": round(case_gm * 100.0, 2),
            "monthly_financials_pct": round(gm_pct * 100.0, 2),
            "chenh_lech_diem_pct": round((gm_pct - case_gm) * 100.0, 2),
            "can_hanh_dong": "Kiểm tra phân loại giá vốn và chi phí vận hành giữa báo cáo tổng hợp và P&L từng tháng.",
        })

    case_opex_ratio = _to_float(case.get("chi_phi_van_hanh_tren_doanh_thu", 0))
    if rows and rev_12m > 0 and abs(opex_pct - case_opex_ratio) > 0.005:
        discrepancies.append({
            "loai": "chenh_lech_ty_le_opex",
            "ho_so_pct": round(case_opex_ratio * 100.0, 2),
            "monthly_financials_pct": round(opex_pct * 100.0, 2),
            "chenh_lech_diem_pct": round((opex_pct - case_opex_ratio) * 100.0, 2),
            "can_hanh_dong": "Xác minh khoản mục chi phí vận hành cố định/biến đổi chưa hạch toán đồng nhất.",
        })

    if (
        bank_rec["chenh_lech_so_du_tk_vs_ho_so_vnd"] is not None
        and abs(bank_rec["chenh_lech_so_du_tk_vs_ho_so_vnd"]) > 1_000_000
    ):
        discrepancies.append({
            "loai": "chenh_lech_so_du_ngan_hang",
            "ho_so_vnd": bank_rec["tien_kha_dung_ho_so_vnd"],
            "bank_accounts_vnd": bank_rec["tong_so_du_tai_khoan_vnd"],
            "chenh_lech_vnd": bank_rec["chenh_lech_so_du_tk_vs_ho_so_vnd"],
            "can_hanh_dong": "Đối chiếu số dư khả dụng trên tài khoản ngân hàng VND với số dư đầu kỳ mô hình dòng tiền.",
        })

    open_ar = [r for r in receivables if str(r.get("trang_thai", "")).strip() != "da_thu"]
    ar_open_sum = sum(_row_remaining_vnd(r) for r in open_ar)
    confirmed_ar = _to_float(case.get("cong_no_xac_nhan_vnd", 0))
    if open_ar and confirmed_ar > 0 and abs(ar_open_sum - confirmed_ar) / max(confirmed_ar, 1.0) > 0.05:
        discrepancies.append({
            "loai": "chenh_lech_cong_no_phai_thu",
            "tong_ar_con_lai_vnd": int(round(ar_open_sum)),
            "cong_no_xac_nhan_ho_so_vnd": int(round(confirmed_ar)),
            "chenh_lech_vnd": int(round(ar_open_sum - confirmed_ar)),
            "can_hanh_dong": "Rà soát hóa đơn nào đã có xác nhận công nợ và hóa đơn nào còn tranh chấp/quá hạn.",
        })

    open_ap = [p for p in payables if str(p.get("trang_thai", "")).strip() != "da_tra"]
    ap_open_sum = sum(_row_remaining_vnd(p) for p in open_ap)

    gm_target_pts = round((gap_to_breakeven / rev_12m) * 100.0, 2) if (gap_to_breakeven > 0 and rev_12m > 0) else 0.0
    opex_target_cut = int(round(gap_to_breakeven * 0.5)) if gap_to_breakeven > 0 else 0
    monthly_opex_cut = int(round(opex_target_cut / max(len(rows), 1)))
    interest_out_sao_ke = bank_rec["chi_theo_loai_vnd"].get("chi_lai_vay", 0)

    recommendations = [
        {
            "thu_tu": 1,
            "tieu_de": "Tạm dừng vay vốn lưu động mới để bù lỗ vận hành",
            "noi_dung": (
                f"Dự báo 26 tuần thiếu hụt thực tế {cf['thieu_hut_thuc_te_vnd']:,.0f} VND "
                f"(nhu cầu tính cả đệm an toàn {cf['nhu_cau_von_26_tuan_vnd']:,.0f} VND) trong khi "
                f"EBITDA {len(rows)} tháng đạt {int(round(ebitda_12m)):,.0f} VND. Vay mới lúc này "
                f"sẽ làm tăng chi phí lãi vay (sao kê ghi nhận chi lãi {interest_out_sao_ke:,.0f} VND) "
                "mà không tạo được nguồn trả nợ bền vững."
            ),
        },
        {
            "thu_tu": 2,
            "tieu_de": "Tối ưu giá bán, cơ cấu khách hàng/tuyến và giá vốn trực tiếp",
            "noi_dung": (
                f"Biên lợi nhuận gộp hiện ở mức {gm_pct * 100:.2f}% so với tỷ lệ chi phí vận hành/doanh thu "
                f"{opex_pct * 100:.2f}%. Cần cải thiện biên gộp tối thiểu +{gm_target_pts:.2f} điểm % "
                f"(nếu làm đơn lẻ) hoặc +{round(gm_target_pts * 0.5, 2):.2f} điểm % trong kịch bản phối hợp 50/50."
            ),
        },
        {
            "thu_tu": 3,
            "tieu_de": "Cắt giảm và chuyển đổi chi phí vận hành cố định sang biến đổi",
            "noi_dung": (
                f"Rà soát {len(recurring_expenses)} khoản chi định kỳ và các nhóm chi lớn trong sao kê. "
                f"Mục tiêu phối hợp 50/50 là tiết giảm {opex_target_cut:,.0f} VND/năm "
                f"(khoảng {monthly_opex_cut:,.0f} VND/tháng) để kéo EBITDA về điểm hòa vốn."
            ),
        },
        {
            "thu_tu": 4,
            "tieu_de": "Giải phóng dòng tiền nội bộ từ công nợ phải thu & nhà cung cấp",
            "noi_dung": (
                f"Thu hồi nhanh công nợ phải thu còn lại ({int(round(ar_open_sum)):,.0f} VND) "
                f"và đàm phán giãn kỳ hạn công nợ phải trả ({int(round(ap_open_sum)):,.0f} VND) "
                "nhằm giảm đáy âm dòng tiền ngắn hạn mà không tăng đòn bẩy nợ."
            ),
        },
        {
            "thu_tu": 5,
            "tieu_de": "Bổ sung vốn chủ sở hữu & tái cấu trúc lịch trả nợ hiện hữu",
            "noi_dung": (
                "Nếu bắt buộc duy trì hoạt động trong giai đoạn tái cơ cấu, ưu tiên nguồn vốn chủ sở hữu "
                "hoặc đàm phán gia hạn/cơ cấu kỳ hạn với ngân hàng hiện hữu. Chỉ xem xét cấp hạn mức mới "
                "sau khi EBITDA quay lại dương ổn định tối thiểu 1–2 quý liên tiếp."
            ),
        },
    ]

    return {
        "ket_luan": "Thâm hụt mang tính cơ cấu — không nên vay thêm vốn lưu động trước khi tái cấu trúc biên lợi nhuận và chi phí.",
        "pnl_12_thang": {
            "so_thang_du_lieu": len(rows),
            "doanh_thu_vnd": int(round(rev_12m)),
            "gia_von_vnd": int(round(cogs_12m)),
            "loi_nhuan_gop_vnd": int(round(gp_12m)),
            "chi_phi_van_hanh_vnd": int(round(opex_12m)),
            "ebitda_vnd": int(round(ebitda_12m)),
            "bien_ln_gop_pct": round(gm_pct * 100.0, 2),
            "ty_le_opex_tren_doanh_thu_pct": round(opex_pct * 100.0, 2),
            "bien_ebitda_pct": round(ebitda_margin_pct * 100.0, 2),
            "so_thang_ebitda_am": neg_ebitda_months,
            "thang_xau_nhat": worst_month,
            "thang_tot_nhat": best_month,
            "chi_tiet_tung_thang": monthly_series,
            "evidence": {"ebitda_12_thang_vnd": e_ebitda},
        },
        "don_bay_hoa_von": breakeven_levers,
        "phan_tich_dong_tien_26_tuan": {
            "thieu_hut_thuc_te_vnd": cf["thieu_hut_thuc_te_vnd"],
            "muc_an_toan_vnd": cf["muc_an_toan_vnd"],
            "nhu_cau_von_26_tuan_vnd": cf["nhu_cau_von_26_tuan_vnd"],
            "tuan_am_dau_tien": cf["tuan_am_dau_tien"],
            "tuan_so_du_thap_nhat": cf["tuan_so_du_thap_nhat"],
        },
        "doi_soat_sao_ke_ngan_hang": bank_rec,
        "mau_thuan_du_lieu_can_doi_chieu": discrepancies,
        "khuyen_nghi_tai_cau_truc": recommendations,
    }


# ==============================================================================
# 6. MỤC 6.3: PHƯƠNG ÁN VPBANK THAY THẾ, BỘ CHẠY TỔNG HỢP & PAYLOAD CHO RM UI
# ==============================================================================
def build_vpbank_alternative_section_6_3(
    case: Dict[str, Any],
    eligible_credit: List[Dict[str, Any]],
    rejected_products: List[Dict[str, Any]],
    decision_code: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Thực thi quy tắc mục 6.3 của đề bài:
    - Với ca phạm vi thị trường (thi_truong), nếu phương án đứng đầu không phải VPBank:
      + Đính kèm phương án VPBank gần nhất (P-VPB-REV trong danh mục thị trường),
      + So sánh trực tiếp và nêu điều kiện để VPBank trở thành lựa chọn tốt hơn,
      + Hoặc chỉ rõ lý do/điều kiện đang chặn gói VPBank nếu chưa đủ điều kiện.
    """
    if str(case["pham_vi_tu_van"]).strip() != "thi_truong":
        return None

    is_structural = (decision_code == "khong_nen_vay_thieu_hut_co_cau")
    if not is_structural and eligible_credit and eligible_credit[0]["nha_cung_cap"] == "VPBank":
        return None

    eligible_vpb = [p for p in eligible_credit if p["nha_cung_cap"] == "VPBank"]
    if eligible_vpb:
        vpb = eligible_vpb[0]
        top = eligible_credit[0]
        rank_idx = eligible_credit.index(vpb) + 1
        cost_diff = vpb["chi_phi_uoc_tinh_vnd"] - top["chi_phi_uoc_tinh_vnd"]
        status = (
            "du_dieu_kien_nhung_khong_khuyen_nghi_vay"
            if is_structural
            else "du_dieu_kien_thay_the"
        )
        prefix_note = (
            "[Lưu ý: Hồ sơ đang ở trạng thái không nên vay do thiếu hụt cơ cấu; thông tin dưới đây chỉ nhằm tham chiếu khả năng đáp ứng hồ sơ] "
            if is_structural
            else ""
        )
        return {
            "trang_thai": status,
            "ma_san_pham": vpb["ma_san_pham"],
            "ten_san_pham": vpb["ten_san_pham"],
            "xep_hang_hien_tai": rank_idx,
            "diem": vpb["diem"],
            "so_tien_de_xuat_vnd": vpb["so_tien_de_xuat_vnd"],
            "chi_phi_uoc_tinh_vnd": vpb["chi_phi_uoc_tinh_vnd"],
            "chenh_lech_chi_phi_so_voi_top1_vnd": cost_diff,
            "so_sanh": (
                f"{prefix_note}{vpb['ma_san_pham']} ({vpb['ten_san_pham']}) xếp hạng #{rank_idx} ({vpb['diem']} điểm), "
                f"tài trợ {vpb['so_tien_de_xuat_vnd']:,.0f} VND với chi phí {vpb['chi_phi_uoc_tinh_vnd']:,.0f} VND "
                f"({cost_diff:+,.0f} VND so với gói đứng đầu {top['ma_san_pham']})."
            ),
            "dieu_kien_de_vpbank_tot_hon": (
                "Cần tái cấu trúc đưa EBITDA dương ổn định trước khi vay. Khi đó, VPBank phù hợp hơn nếu doanh nghiệp muốn cấp hạn mức tuần hoàn linh hoạt dùng nhiều vòng trong 12 tháng hoặc bổ sung TSBĐ nâng trần từ 2 tỷ lên tối đa 8 tỷ VND."
                if is_structural
                else "VPBank trở thành lựa chọn ưu tiên hơn nếu doanh nghiệp muốn cấp hạn mức tuần hoàn linh hoạt dùng nhiều vòng trong 12 tháng mà không phải nộp từng bộ hóa đơn/đơn hàng lẻ, hoặc bổ sung tài sản bảo đảm để nâng trần hạn mức từ 2 tỷ lên tối đa 8 tỷ VND."
            ),
            "ly_do_dang_chan": None,
        }

    vpb_rejected = [r for r in rejected_products if r["nha_cung_cap"] == "VPBank"]
    if not vpb_rejected:
        return None
    vpb_rejected.sort(key=lambda r: (0 if r["ma_san_pham"] == "P-VPB-REV" else 1))
    closest = vpb_rejected[0]
    return {
        "trang_thai": "chua_du_dieu_kien_can_mo_khoa",
        "ma_san_pham": closest["ma_san_pham"],
        "ten_san_pham": closest["ten_san_pham"],
        "so_sanh": "Hiện chưa có gói tín dụng VPBank nào đủ điều kiện áp dụng cho hồ sơ này.",
        "dieu_kien_de_vpbank_tot_hon": (
            "Để mở khóa P-VPB-REV của VPBank, doanh nghiệp cần đáp ứng điều kiện tín chấp (CIC nhóm 1 và "
            "doanh thu 12 tháng >= 20 tỷ VND) hoặc bổ sung tài sản bảo đảm cứng / hàng tồn kho hợp lệ."
        ),
        "ly_do_dang_chan": closest["ly_do"],
    }


def build_rm_ui_payload(result: Dict[str, Any]) -> Dict[str, Any]:
    """Chuẩn hóa JSON 3 màn hình cho Frontend RM (tích hợp mã E-xxxx để click-to-trace)."""
    cf = result["tom_tat_dong_tien"]
    top_credit = result["phuong_an_tin_dung_xep_hang"][0] if result["phuong_an_tin_dung_xep_hang"] else None
    return {
        "man_1_tong_quan": {
            "ho_so": result["ho_so_an_danh"],
            "ma_quyet_dinh": result["ma_quyet_dinh"],
            "kpi_dong_tien": {
                "tien_kha_dung_vnd": cf["tien_kha_dung_vnd"],
                "muc_an_toan_vnd": cf["muc_an_toan_vnd"],
                "so_du_thap_nhat_vnd": cf["so_du_thap_nhat_vnd"],
                "tuan_so_du_thap_nhat": cf["tuan_so_du_thap_nhat"],
                "thieu_hut_thuc_te_vnd": cf["thieu_hut_thuc_te_vnd"],
                "nhu_cau_von_26_tuan_vnd": cf["nhu_cau_von_26_tuan_vnd"],
                "nhu_cau_von_13_tuan_vnd": cf["nhu_cau_von_13_tuan_vnd"],
            },
            "canh_bao_cua_so_thieu_hut": cf["canh_bao_cua_so_thieu_hut"],
            "evidence_ids": cf["evidence"],
        },
        "man_2_so_sanh_phuong_an": {
            "phuong_an_de_xuat": top_credit,
            "goi_y_ket_hop": result["goi_y_ket_hop"],
            "bang_tin_dung": result["phuong_an_tin_dung_xep_hang"],
            "bang_phi_tin_dung": result["phuong_an_phi_tin_dung"],
            "san_pham_ngan_hang_san_sang_duyet": result["san_pham_ngan_hang_san_sang_duyet"],
            "phuong_an_vpbank_thay_the_muc_6_3": result["phuong_an_vpbank_thay_the_muc_6_3"],
            "san_pham_bi_loai_so_luong": len(result["san_pham_bi_loai"]),
        },
        "man_3_ho_so_va_giai_thich": {
            "loi_ich_rong": result["loi_ich_rong"],
            "checklist_giay_to": result["checklist_giay_to"],
            "phan_tich_thieu_hut_co_cau": result["phan_tich_thieu_hut_co_cau"],
            "so_chung_cu_count": len(result["so_chung_cu"]),
            "so_chung_cu": result["so_chung_cu"],
        },
    }


def evaluate_case(bundle: Dict[str, Any], products: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Chạy toàn bộ động cơ tính toán cứng cho một hồ sơ SME."""
    case = bundle["case"]
    ledger = EvidenceLedger()

    # Bước 1 & 2: Dòng tiền 26 tuần, mức an toàn và nhu cầu vốn
    cf = compute_cashflow_and_need(case, bundle.get("weekly_cashflow", []), ledger)
    need_vnd = cf["nhu_cau_von_26_tuan_vnd"]

    # Bước 3: Sàng lọc 10 điều kiện Phụ lục A + chấm điểm theo luật tham chiếu
    scoped_products = get_products_in_scope(case, products)
    ranked_credit: List[Dict[str, Any]] = []
    rejected_products: List[Dict[str, Any]] = []

    for prod in scoped_products:
        app_a_ok, app_a_reason = check_appendix_a_eligibility(case, prod)
        if app_a_ok == 0:
            rejected_products.append({
                "ma_san_pham": prod["ma_san_pham"],
                "ten_san_pham": prod["ten_san_pham"],
                "nha_cung_cap": prod["nha_cung_cap"],
                "phu_hop_phu_luc_a": 0,
                "ly_do": app_a_reason,
            })
            continue

        eval_res = evaluate_credit_product(
            case, prod, cf, bundle.get("sales_orders", []), bundle.get("receivables", []), ledger
        )
        if not eval_res["eligible_for_funding"]:
            rejected_products.append({
                "ma_san_pham": prod["ma_san_pham"],
                "ten_san_pham": prod["ten_san_pham"],
                "nha_cung_cap": prod["nha_cung_cap"],
                "phu_hop_phu_luc_a": 1,
                "ly_do": eval_res["reject_reason"],
            })
        else:
            ranked_credit.append(eval_res)

    ranked_credit.sort(key=lambda x: (-x["diem"], x["chi_phi_uoc_tinh_vnd"], x["so_ngay_giai_ngan"]))

    # Bước 4: Phương án phi tín dụng
    non_credit_options = build_non_credit_options(
        case, cf, bundle.get("receivables", []), bundle.get("payables", []), ledger
    )

    # Bước 5: Chốt mã quyết định & tách riêng sản phẩm đủ điều kiện khi thiếu hụt cơ cấu
    bank_ready_products: List[Dict[str, Any]] = []
    structural_analysis: Optional[Dict[str, Any]] = None

    if need_vnd <= 0:
        decision_code = "khong_can_von"
        recommended_credit = None
    else:
        cov_70 = [p for p in ranked_credit if p["ty_le_dap_ung"] >= 0.70]
        cov_45 = [p for p in ranked_credit if p["ty_le_dap_ung"] >= 0.45]
        if cov_70:
            recommended_credit = cov_70[0]
            decision_code = NHOM_TO_DECISION.get(recommended_credit["nhom"], recommended_credit["nhom"])
        elif cov_45:
            recommended_credit = cov_45[0]
            decision_code = "tai_tro_mot_phan_va_von_chu"
        else:
            recommended_credit = None
            decision_code = "khong_du_dieu_kien_tin_dung"

        gross_margin = _to_float(case.get("loi_nhuan_gop_pct", 0))
        opex_ratio = _to_float(case.get("chi_phi_van_hanh_tren_doanh_thu", 0))
        opex_month = _to_float(case.get("chi_phi_van_hanh_thang_vnd", 0))
        if (opex_ratio - gross_margin) > 0.005 and need_vnd > opex_month:
            decision_code = "khong_nen_vay_thieu_hut_co_cau"
            bank_ready_products = ranked_credit
            ranked_credit = []
            recommended_credit = None

    # Bước 5b: Lợi ích ròng, gợi ý kết hợp 2 sản phẩm & checklist giấy tờ thiếu
    net_benefit = compute_net_benefit(case, recommended_credit, bundle.get("sales_orders", []), ledger)
    combo_suggestion = suggest_combo_funding(need_vnd, ranked_credit, recommended_credit, ledger)
    doc_checklist = build_missing_documents_checklist(bundle.get("credit_file_items", []))

    # Bước 5c: Phân tích thiếu hụt cơ cấu / P&L 12 tháng
    monthly_fin = bundle.get("monthly_financials", [])
    has_neg_ebitda = False
    if monthly_fin:
        ebitda_sum = sum(
            _to_float(r.get("ebitda_vnd"))
            if (r.get("ebitda_vnd") is not None and str(r.get("ebitda_vnd")).strip() != "")
            else (
                _to_float(r.get("doanh_thu_vnd"))
                - _to_float(r.get("gia_von_vnd"))
                - _to_float(r.get("chi_phi_van_hanh_vnd"))
            )
            for r in monthly_fin
        )
        has_neg_ebitda = (ebitda_sum < 0)

    if decision_code == "khong_nen_vay_thieu_hut_co_cau" or has_neg_ebitda:
        structural_analysis = build_structural_deficit_analysis(
            case=case,
            cf=cf,
            monthly_financials=monthly_fin,
            bank_accounts=bundle.get("bank_accounts", []),
            bank_transactions=bundle.get("bank_transactions", []),
            receivables=bundle.get("receivables", []),
            payables=bundle.get("payables", []),
            recurring_expenses=bundle.get("recurring_expenses", []),
            ledger=ledger,
        )

    # Bước 6: Mục 6.3 Phương án VPBank thay thế
    candidate_pool = bank_ready_products if decision_code == "khong_nen_vay_thieu_hut_co_cau" else ranked_credit
    vpbank_alt = build_vpbank_alternative_section_6_3(
        case, candidate_pool, rejected_products, decision_code=decision_code
    )

    result = {
        "ho_so_an_danh": mask_pii_payload(case),
        "ma_quyet_dinh": decision_code,
        "tom_tat_dong_tien": {
            "tien_kha_dung_vnd": cf["tien_kha_dung_vnd"],
            "muc_an_toan_vnd": cf["muc_an_toan_vnd"],
            "so_du_thap_nhat_vnd": cf["so_du_thap_nhat_vnd"],
            "tuan_so_du_thap_nhat": cf["tuan_so_du_thap_nhat"],
            "thieu_hut_thuc_te_vnd": cf["thieu_hut_thuc_te_vnd"],
            "phan_dem_an_toan_trong_nhu_cau_vnd": cf["phan_dem_an_toan_trong_nhu_cau_vnd"],
            "tuan_am_dau_tien": cf["tuan_am_dau_tien"],
            "tuan_duoi_muc_an_toan_dau_tien": cf["tuan_duoi_muc_an_toan_dau_tien"],
            "nhu_cau_von_26_tuan_vnd": cf["nhu_cau_von_26_tuan_vnd"],
            "nhu_cau_von_13_tuan_vnd": cf["nhu_cau_von_13_tuan_vnd"],
            "thieu_hut_chi_o_tuan_14_den_26": cf["thieu_hut_chi_o_tuan_14_den_26"],
            "canh_bao_cua_so_thieu_hut": cf["canh_bao_cua_so_thieu_hut"],
            "evidence": cf["evidence"],
        },
        "dong_tien_26_tuan": cf["series"],
        "phuong_an_tin_dung_xep_hang": ranked_credit,
        "goi_y_ket_hop": combo_suggestion,
        "san_pham_ngan_hang_san_sang_duyet": bank_ready_products,
        "phuong_an_phi_tin_dung": non_credit_options,
        "loi_ich_rong": net_benefit,
        "checklist_giay_to": doc_checklist,
        "san_pham_bi_loai": rejected_products,
        "phuong_an_vpbank_thay_the_muc_6_3": vpbank_alt,
        "phan_tich_thieu_hut_co_cau": structural_analysis,
        "so_chung_cu": ledger.items,
    }
    result["rm_ui_payload"] = build_rm_ui_payload(result)
    return result


if __name__ == "__main__":
    import sys

    data_root = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")
    repo = DatasetRepository(data_root)
    for demo_id in ["SME0009", "SME1091", "SME0007"]:
        try:
            bundle = repo.load_case_bundle(demo_id)
            out = evaluate_case(bundle, repo.products)
            print(f"================ {demo_id} ================")
            print(json.dumps({
                "ma_quyet_dinh": out["ma_quyet_dinh"],
                "tom_tat_dong_tien": out["tom_tat_dong_tien"],
                "top_tin_dung": [
                    {
                        "ma": p["ma_san_pham"],
                        "ncc": p["nha_cung_cap"],
                        "so_tien": p["so_tien_de_xuat_vnd"],
                        "chi_phi": p["chi_phi_uoc_tinh_vnd"],
                        "diem": p["diem"],
                        "co_so_lai_suat": p["co_so_lai_suat"],
                    }
                    for p in out["phuong_an_tin_dung_xep_hang"]
                ],
                "goi_y_ket_hop": out["goi_y_ket_hop"],
                "loi_ich_rong": out["loi_ich_rong"],
                "checklist_giay_to_thieu": out["checklist_giay_to"]["so_muc_thieu"],
                "vpbank_thay_the_muc_6_3": out["phuong_an_vpbank_thay_the_muc_6_3"],
                "co_phan_tich_thieu_hut_co_cau": out["phan_tich_thieu_hut_co_cau"] is not None,
            }, ensure_ascii=False, indent=2))
        except KeyError as e:
            print(e)