from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
import csv
import json
import math
import sqlite3


# ==============================================================================
# 0. SỔ CHỨNG CỨ (EVIDENCE LEDGER) & CHE DỮ LIỆU NHẠY CẢM (PII MASKING)
# ==============================================================================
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
        "case_id": case_row["case_id"],
        "sme_id": case_row["sme_id"],
        "ten_doanh_nghiep_an_danh": f"[DN_{case_row['sme_id']}]",
        "ma_so_thue_an_danh": "[MST_AN_DANH]",
        "loai_hinh": case_row["loai_hinh"],
        "nganh": case_row["nganh"],
        "tinh_thanh": case_row["tinh_thanh"],
        "pham_vi_tu_van": case_row["pham_vi_tu_van"],
    }


# ==============================================================================
# 1. TẦNG ĐỌC DỮ LIỆU TỪ THƯ MỤC DATA/ (CSV HOẶC SQLITE)
# ==============================================================================
class DatasetRepository:
    """Đọc dữ liệu chuẩn theo DATA_DICTIONARY.md, hỗ trợ cả thư mục CSV và SQLite."""

    def __init__(self, root_dir: str | Path) -> None:
        self.root = Path(root_dir)
        self.data_dir = self.root / "data" if (self.root / "data").exists() else self.root
        self.products = self._read_csv("financing_products.csv")
        self.pain_points = self._read_csv("pain_points.csv")
        self.sales_orders = self._read_csv("sales_orders.csv") if (self.data_dir / "sales_orders.csv").exists() else []

    def _read_csv(self, filename: str) -> List[Dict[str, str]]:
        path = self.data_dir / filename
        with path.open("r", encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))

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
            cur.execute("SELECT * FROM working_capital_cases WHERE case_id = ? OR sme_id = ?", (case_id, case_id))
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
                "weekly_cashflow": sorted(fetch_all("weekly_cashflow_forecast"), key=lambda r: int(r["tuan"])),
                "receivables": fetch_all("accounts_receivable"),
                "payables": fetch_all("accounts_payable"),
                "sales_orders": fetch_all("sales_orders"),
                "recurring_expenses": fetch_all("recurring_expenses"),
                "monthly_financials": fetch_all("monthly_financials"),
                "credit_file_items": fetch_all("credit_file_items"),
            }
        finally:
            conn.close()

    def _load_from_csv(self, case_id: str) -> Dict[str, Any]:
        cases = self._read_csv("working_capital_cases.csv")
        matched = [r for r in cases if r["case_id"] == case_id or r["sme_id"] == case_id]
        if not matched:
            raise KeyError(f"Không tìm thấy hồ sơ {case_id} trong working_capital_cases.csv")
        case_dict = matched[0]
        sme_id = case_dict["sme_id"]

        def filter_csv(fname: str) -> List[Dict[str, Any]]:
            p = self.data_dir / fname
            if not p.exists():
                return []
            return [r for r in self._read_csv(fname) if r.get("sme_id") == sme_id]

        return {
            "case": case_dict,
            "weekly_cashflow": sorted(filter_csv("weekly_cashflow_forecast.csv"), key=lambda r: int(r["tuan"])),
            "receivables": filter_csv("accounts_receivable.csv"),
            "payables": filter_csv("accounts_payable.csv"),
            "sales_orders": [r for r in self.sales_orders if r.get("sme_id") == sme_id],
            "recurring_expenses": filter_csv("recurring_expenses.csv"),
            "monthly_financials": filter_csv("monthly_financials.csv"),
            "credit_file_items": filter_csv("credit_file_items.csv"),
        }


# ==============================================================================
# 2. TÍNH DÒNG TIỀN 26 TUẦN, MỨC AN TOÀN & NHU CẦU VỐN (TASK 3)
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
    """
    ledger = ledger or EvidenceLedger()
    opening_vnd = int(round(float(case["tien_kha_dung_vnd"])))
    opex_month_vnd = float(case["chi_phi_van_hanh_thang_vnd"])

    safety_buffer_vnd = int(round(max((14.0 / 30.0) * opex_month_vnd, 30_000_000.0), -3))
    e_safe = ledger.add(
        "muc_an_toan_vnd",
        safety_buffer_vnd,
        "VND",
        f"round(max(14/30 * {opex_month_vnd:,.0f}, 30,000,000), -3)",
        "working_capital_cases.chi_phi_van_hanh_thang_vnd",
    )

    rows_sorted = sorted(weekly_rows, key=lambda r: int(r["tuan"]))
    b_prev = opening_vnd
    series: List[Dict[str, Any]] = []

    min_bal_26: Optional[int] = None
    min_week_26: Optional[int] = None
    min_bal_13: Optional[int] = None
    min_week_13: Optional[int] = None

    first_neg_week: Optional[int] = None
    first_below_safety_week: Optional[int] = None

    for r in rows_sorted:
        week = int(r["tuan"])
        inflow = int(round(float(r["thu_ky_vong_vnd"])))
        outflow = int(round(float(r["chi_ky_vong_vnd"])))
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

    raw_need_26 = max(0.0, float(safety_buffer_vnd - min_bal_26))
    need_26_vnd = int(math.ceil(raw_need_26 / 1_000_000.0) * 1_000_000)

    raw_need_13 = max(0.0, float(safety_buffer_vnd - min_bal_13))
    need_13_vnd = int(math.ceil(raw_need_13 / 1_000_000.0) * 1_000_000)

    e_min = ledger.add(
        "so_du_thap_nhat_26_tuan_vnd",
        min_bal_26,
        "VND",
        f"min(B(1)..B(26)) đạt đáy tại tuần {min_week_26}",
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

    return {
        "tien_kha_dung_vnd": opening_vnd,
        "muc_an_toan_vnd": safety_buffer_vnd,
        "so_du_thap_nhat_vnd": min_bal_26,
        "tuan_so_du_thap_nhat": min_week_26,
        "tuan_am_dau_tien": first_neg_week,
        "tuan_duoi_muc_an_toan_dau_tien": first_below_safety_week,
        "nhu_cau_von_26_tuan_vnd": need_26_vnd,
        "so_du_thap_nhat_13_tuan_vnd": min_bal_13,
        "tuan_so_du_thap_nhat_13_tuan": min_week_13,
        "nhu_cau_von_13_tuan_vnd": need_13_vnd,
        "thieu_hut_chi_o_tuan_14_den_26": shortfall_only_in_w14_26,
        "series": series,
        "evidence": {
            "muc_an_toan_vnd": e_safe,
            "so_du_thap_nhat_vnd": e_min,
            "nhu_cau_von_26_tuan_vnd": e_need,
        },
    }


# ==============================================================================
# 3. XÉT 10 ĐIỀU KIỆN PHỤ LỤC A (KHỚP 100% PRACTICE_T1_ELIGIBILITY.CSV)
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
    Xét 10 điều kiện ràng buộc ở Phụ lục A (trả về (phu_hop, ly_do)).
    Khớp chính xác với practice_t1_eligibility.csv.
    """
    ma_sp = str(product["ma_san_pham"]).strip()
    loai_hinh = str(case["loai_hinh"]).strip()
    doi_tuong_sp = str(product["doi_tuong"]).strip()

    # 1. Đối tượng khách hàng
    if doi_tuong_sp == "ho_kinh_doanh" and loai_hinh != "Hộ kinh doanh":
        return 0, "Sản phẩm chỉ dành cho hộ kinh doanh"
    if doi_tuong_sp == "doanh_nghiep" and loai_hinh == "Hộ kinh doanh":
        return 0, "Sản phẩm chỉ dành cho doanh nghiệp"

    # 2. Nợ quá hạn, ngoại lệ doanh thu sàn TMĐT & nhóm nợ CIC
    if int(float(case.get("no_qua_han", 0))) == 1:
        return 0, "Đang có nợ quá hạn - kênh không nhận hồ sơ mới"

    nguon = str(product.get("nguon_tai_san", "")).strip()
    san_cho_ve = float(case.get("doanh_thu_san_cho_ve_vnd", 0))
    if nguon == "tin_chap" and san_cho_ve > 0:
        return 0, "Doanh thu sàn đang bị giữ nên dùng kênh ứng doanh thu sàn, không dùng tín chấp chung"

    cic_nhom = int(float(case.get("nhom_no_cic", 1)))
    cic_toi_da = int(float(product.get("cic_toi_da", 1)))
    if cic_nhom > cic_toi_da:
        return 0, f"Nhóm nợ CIC {cic_nhom} vượt trần {cic_toi_da}"

    # 3. Thời gian hoạt động (tháng / năm)
    so_thang = int(float(case.get("so_thang_hoat_dong", 0)))
    min_thang = max(
        int(float(product.get("so_thang_hoat_dong_toi_thieu", 0))),
        int(float(product.get("so_nam_hoat_dong_toi_thieu", 0))) * 12,
    )
    if so_thang < min_thang:
        return 0, "Chưa đủ số tháng hoạt động"

    # 4. Ngành nghề áp dụng (so sánh bằng ma_nganh)
    nganh_ap_dung = str(product.get("nganh_ap_dung", "all")).strip()
    if nganh_ap_dung != "all":
        allowed_nganh = [x.strip() for x in nganh_ap_dung.split("|") if x.strip()]
        ma_nganh = str(case.get("ma_nganh", case.get("nganh", ""))).strip()
        if ma_nganh not in allowed_nganh:
            return 0, "Sản phẩm không áp dụng cho ngành này"

    # 5. Doanh thu 12 tháng tối thiểu
    doanh_thu = float(case.get("doanh_thu_12_thang_vnd", 0))
    min_doanh_thu = float(product.get("doanh_thu_toi_thieu_vnd", 0))
    if doanh_thu < min_doanh_thu:
        return 0, "Doanh thu 12 tháng dưới mức tối thiểu"

    # 6. Điều kiện đặc thù P-VPB-OD-HDDT và P-VPB-LIMIT
    if ma_sp == "P-VPB-OD-HDDT" and int(float(case.get("co_hoa_don_dien_tu", 0))) == 0:
        return 0, "Chưa dùng hóa đơn điện tử"
    if ma_sp == "P-VPB-LIMIT" and str(case.get("ngan_hang_chinh", "")).strip() != "VPBank":
        return 0, "Ngân hàng giao dịch chính không phải VPBank"

    # 7. Chương trình tài trợ chuỗi cung ứng (SCF)
    if int(float(product.get("yeu_cau_chuong_trinh_scf", 0))) == 1 and int(float(case.get("co_chuong_trinh_chuoi", 0))) == 0:
        return 0, "Người mua chưa mở chương trình tài trợ chuỗi"

    # 8. Tài sản bảo đảm
    yeu_cau_tsbd = str(product.get("yeu_cau_tsbd", "khong")).strip()
    loai_tsbd = str(case.get("loai_tsbd", "khong")).strip()
    gia_tri_tsbd = float(case.get("gia_tri_tsbd_vnd", 0))

    has_hard = (loai_tsbd in HARD_COLLATERAL_TYPES) and (gia_tri_tsbd > 0)
    has_inv_or_hard = (loai_tsbd in INVENTORY_OR_HARD_TYPES) and (gia_tri_tsbd > 0)
    has_agri_or_hard = (loai_tsbd in AGRI_OR_HARD_TYPES) and (gia_tri_tsbd > 0)

    if yeu_cau_tsbd == "cung" and not has_hard:
        return 0, "Thiếu tài sản bảo đảm cứng"
    if yeu_cau_tsbd == "hang_ton" and not has_inv_or_hard:
        return 0, "Không có hàng tồn hoặc tài sản mà sản phẩm nhận"
    if yeu_cau_tsbd == "dat_nong_nghiep" and not has_agri_or_hard:
        return 0, "Thiếu tài sản bảo đảm nông nghiệp"

    # 9. Nguồn tài trợ & ngoại lệ doanh thu sàn TMĐT đang bị giữ
    nguon = str(product.get("nguon_tai_san", "")).strip()
    san_cho_ve = float(case.get("doanh_thu_san_cho_ve_vnd", 0))
    if nguon == "tin_chap" and san_cho_ve > 0:
        return 0, "Doanh thu sàn đang bị giữ nên dùng kênh ứng doanh thu sàn, không dùng tín chấp chung"

    if nguon == "khoan_phai_thu" and float(case.get("cong_no_xac_nhan_vnd", 0)) <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "don_hang" and float(case.get("chi_phi_don_hang_vnd", 0)) <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "chung_tu_xuat" and (
        int(float(case.get("co_bo_chung_tu_xuat", 0))) == 0 or float(case.get("chung_tu_xuat_vnd", 0)) <= 0
    ):
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"
    if nguon == "san_tmdt" and san_cho_ve <= 0:
        return 0, "Không có nguồn tài trợ phù hợp với sản phẩm"

    # 10. Điều kiện riêng của P-VPB-REV (tín chấp chỉ khi CIC 1 & doanh thu >= 20 tỷ; ngược lại phải có TSBĐ cứng/hàng tồn)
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
    disburse_days = int(float(product.get("so_ngay_giai_ngan", 1)))
    nguon = str(product.get("nguon_tai_san", "")).strip()

    # Tìm tuần số dư vượt lại mức an toàn sau tuần đáy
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
        open_ar = [r for r in receivables if str(r.get("trang_thai", "")) != "da_thu"]
        dates = [_parse_date(r.get("han_thanh_toan", "")) for r in open_ar]
        valid = [d for d in dates if d is not None]
        if valid:
            return max(7, (max(valid) - eval_dt).days - disburse_days)

    return cf_recovery_days


def _compute_interest_rate(case: Dict[str, Any], product: Dict[str, Any]) -> float:
    ma_sp = str(product["ma_san_pham"]).strip()
    if ma_sp in {"P-EXIST", "P-VPB-LIMIT"}:
        return round(float(case.get("lai_suat_han_muc_hien_huu", 0.0)), 4)

    r_min = float(product["lai_suat_nam_toi_thieu"])
    r_max = float(product["lai_suat_nam_toi_da"])
    if abs(r_max - r_min) < 1e-9:
        return round(r_min, 4)

    cic = int(float(case.get("nhom_no_cic", 1)))
    cic_coef = {1: 0.15, 2: 0.55, 3: 0.85}.get(cic, 1.0)
    age_addon = 0.10 if float(case.get("so_nam_hoat_dong", 0)) < 3 else 0.0
    coef = min(1.0, cic_coef + age_addon)
    return round(r_min + coef * (r_max - r_min), 4)


def _get_source_cap(case: Dict[str, Any], product: Dict[str, Any]) -> Tuple[float, float]:
    """Trả về (trần_sản_phẩm_vnd, giá_trị_nguồn_vnd) trước khi nhân tỷ lệ ứng trước."""
    ma_sp = str(product["ma_san_pham"]).strip()
    nguon = str(product["nguon_tai_san"]).strip()
    prod_cap = float(product.get("han_muc_toi_da_vnd", 0))

    loai_tsbd = str(case.get("loai_tsbd", "khong")).strip()
    gia_tri_tsbd = float(case.get("gia_tri_tsbd_vnd", 0))
    has_inv_or_hard = (loai_tsbd in INVENTORY_OR_HARD_TYPES) and (gia_tri_tsbd > 0)

    if nguon == "han_muc_hien_huu":
        unused = float(case.get("han_muc_chua_dung_vnd", 0))
        return unused, unused

    if ma_sp == "P-VPB-REV":
        # Theo recommendation-logic.md: tín chấp trần 2 tỷ; có TSBĐ cứng/hàng tồn trần 8 tỷ
        effective_cap = 8_000_000_000.0 if has_inv_or_hard else 2_000_000_000.0
        source_val = gia_tri_tsbd if has_inv_or_hard else effective_cap
        return effective_cap, source_val

    if nguon in {"tsbd_cung", "hang_ton_hoac_tsbd", "nong_san"}:
        return prod_cap, gia_tri_tsbd
    if nguon == "khoan_phai_thu":
        return prod_cap, float(case.get("cong_no_xac_nhan_vnd", 0))
    if nguon == "don_hang":
        return prod_cap, float(case.get("chi_phi_don_hang_vnd", 0))
    if nguon == "chung_tu_xuat":
        return prod_cap, float(case.get("chung_tu_xuat_vnd", 0))
    if nguon == "san_tmdt":
        return prod_cap, float(case.get("doanh_thu_san_cho_ve_vnd", 0))
    if nguon == "chuoi_cung_ung":
        scf_base = float(case.get("cong_no_xac_nhan_vnd", 0)) or float(case.get("chi_phi_don_hang_vnd", 0)) or prod_cap
        return prod_cap, scf_base

    # tin_chap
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
        return {"eligible_for_funding": False, "reject_reason": "Không phát sinh thiếu hụt trong cửa sổ dự báo"}

    cap_vnd, source_vnd = _get_source_cap(case, product)
    advance_ratio = float(product.get("ty_le_ung_truoc", 1.0))
    amount_vnd = int(round(min(float(need_vnd), cap_vnd, source_vnd * advance_ratio)))

    if amount_vnd < 50_000_000:
        return {"eligible_for_funding": False, "reject_reason": "Số tiền có thể tài trợ dưới 50 triệu"}

    usage_days = _estimate_usage_days(case, product, cf, sales_orders, receivables)
    max_tenor_days = int(float(product.get("ky_han_toi_da_ngay", 365)))
    if usage_days > 1.5 * max_tenor_days:
        return {"eligible_for_funding": False, "reject_reason": "Số ngày dùng vốn vượt 1,5 lần kỳ hạn tối đa"}

    rate_year = _compute_interest_rate(case, product)
    fee_pct = float(product.get("phi_khoan_vay_pct", 0.0))
    cost_vnd = int(round(amount_vnd * (rate_year * (usage_days / 365.0) + fee_pct)))
    effective_apr = round((cost_vnd / max(amount_vnd, 1)) * (365.0 / max(usage_days, 1)), 4)

    coverage_ratio = min(1.0, amount_vnd / float(need_vnd))
    cost_score = max(0.0, min(1.0, (0.10 - (cost_vnd / float(amount_vnd))) / 0.10))

    eval_dt = _parse_date(case.get("ngay_danh_gia", "2026-12-03")) or datetime(2026, 12, 3)
    crit_dt = _parse_date(case.get("ngay_chi_trong_yeu", ""))
    days_to_crit = (crit_dt - eval_dt).days if crit_dt else 7
    if cf["tuan_am_dau_tien"] == 1:
        days_to_crit = min(days_to_crit, 4)

    self_buffer_days = int(float(case.get("so_ngay_co_the_tu_xoay", 0)))
    disburse_days = int(float(product.get("so_ngay_giai_ngan", 1)))
    is_timely = disburse_days <= (days_to_crit + self_buffer_days)
    timely_score = 1.0 if is_timely else 0.15
    tenor_score = 1.0 if usage_days <= max_tenor_days else 0.5

    urgent_mode = (days_to_crit <= 4) and (self_buffer_days == 0)
    if urgent_mode:
        raw_score = 100.0 * (0.30 * coverage_ratio + 0.16 * cost_score + 0.40 * timely_score + 0.14 * tenor_score)
    else:
        raw_score = 100.0 * (0.34 * coverage_ratio + 0.36 * cost_score + 0.16 * timely_score + 0.14 * tenor_score)

    tenor_penalty = 25.0 if usage_days > 1.25 * max_tenor_days else 0.0
    final_score = round(max(0.0, raw_score - tenor_penalty), 2)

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
        f"financing_products.{ma_sp} (co_so_lai_suat={product.get('co_so_lai_suat')})",
    )

    return {
        "eligible_for_funding": True,
        "loai_phuong_an": "tin_dung",
        "ma_san_pham": ma_sp,
        "ten_san_pham": product["ten_san_pham"],
        "nha_cung_cap": product["nha_cung_cap"],
        "nhom": product["nhom"],
        "pham_vi": product["pham_vi"],
        "co_so_lai_suat": product.get("co_so_lai_suat", "minh_hoa"),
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


def build_non_credit_options(
    case: Dict[str, Any],
    cf: Dict[str, Any],
    receivables: List[Dict[str, Any]],
    payables: List[Dict[str, Any]],
    ledger: EvidenceLedger,
) -> List[Dict[str, Any]]:
    """
    Bước 7: Xây dựng & định lượng chi phí phương án phi tín dụng để đặt lên cùng bàn cân:
    1. Chiết khấu khuyến khích khách mua trả sớm (thu hồi công nợ nhanh)
    2. Giãn thời hạn thanh toán nhà cung cấp (bỏ chiết khấu thanh toán sớm)
    """
    need_vnd = cf["nhu_cau_von_26_tuan_vnd"]
    if need_vnd <= 0:
        return []

    options: List[Dict[str, Any]] = []

    open_ar = [r for r in receivables if str(r.get("trang_thai", "")) != "da_thu"]
    total_ar = sum(float(r.get("con_lai", 0)) for r in open_ar) if open_ar else float(case.get("cong_no_xac_nhan_vnd", 0))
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
            f"min(nhu_cau={need_vnd:,.0f}, AR_con_lai={total_ar:,.0f}) * 1.5% (thu sớm {days_saved} ngày)",
            "accounts_receivable (trang_thai != da_thu)",
        )
        options.append({
            "loai_phuong_an": "phi_tin_dung",
            "ma_san_pham": "PHI-TD-THU-NO-SOM",
            "ten_san_pham": "Chiết khấu 1,5% khuyến khích khách hàng thanh toán sớm 30 ngày",
            "nha_cung_cap": "Nội bộ doanh nghiệp (Quản trị công nợ phải thu)",
            "nhom": "phi_tin_dung",
            "so_tien_de_xuat_vnd": covered,
            "ty_le_dap_ung": round(covered / float(need_vnd), 4),
            "so_ngay_dung_von": days_saved,
            "so_ngay_giai_ngan": 3,
            "chi_phi_uoc_tinh_vnd": cost_vnd,
            "lai_suat_quy_doi_nam": apr,
            "evidence": {"chi_phi_uoc_tinh_vnd": e_id},
        })

    open_ap = [p for p in payables if str(p.get("trang_thai", "")) != "da_tra"]
    total_ap = sum(float(p.get("con_lai", 0)) for p in open_ap)
    if total_ap > 0:
        covered = int(min(float(need_vnd), total_ap))
        forfeit_disc = 0.02  # Bỏ chiết khấu 2% để giãn thanh toán thêm 20 ngày (ví dụ 2/10 net 30)
        extra_days = 20
        cost_vnd = int(round(covered * forfeit_disc))
        apr = round((forfeit_disc / (1.0 - forfeit_disc)) * (365.0 / extra_days), 4)
        e_id = ledger.add(
            "chi_phi_phi_tin_dung_gian_no_ncc",
            cost_vnd,
            "VND",
            f"min(nhu_cau={need_vnd:,.0f}, AP_con_lai={total_ap:,.0f}) * 2.0% (giãn {extra_days} ngày)",
            "accounts_payable (trang_thai != da_tra)",
        )
        options.append({
            "loai_phuong_an": "phi_tin_dung",
            "ma_san_pham": "PHI-TD-GIAN-NO-NCC",
            "ten_san_pham": "Thương lượng giãn thanh toán nhà cung cấp thêm 20 ngày (bỏ chiết khấu 2%)",
            "nha_cung_cap": "Nội bộ doanh nghiệp (Thương lượng nhà cung cấp)",
            "nhom": "phi_tin_dung",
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
# 5. MỤC 6.3: PHƯƠNG ÁN VPBANK THAY THẾ (TASK 4) & BỘ CHẠY TỔNG HỢP
# ==============================================================================
def build_vpbank_alternative_section_6_3(
    case: Dict[str, Any],
    ranked_credit: List[Dict[str, Any]],
    rejected_products: List[Dict[str, Any]],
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

    if ranked_credit and ranked_credit[0]["nha_cung_cap"] == "VPBank":
        return None  # Phương án đứng đầu đã là VPBank

    eligible_vpb = [p for p in ranked_credit if p["nha_cung_cap"] == "VPBank"]
    if eligible_vpb:
        vpb = eligible_vpb[0]
        top = ranked_credit[0]
        rank_idx = ranked_credit.index(vpb) + 1
        cost_diff = vpb["chi_phi_uoc_tinh_vnd"] - top["chi_phi_uoc_tinh_vnd"]
        return {
            "trang_thai": "du_dieu_kien_thay_the",
            "ma_san_pham": vpb["ma_san_pham"],
            "ten_san_pham": vpb["ten_san_pham"],
            "xep_hang_hien_tai": rank_idx,
            "diem": vpb["diem"],
            "so_tien_de_xuat_vnd": vpb["so_tien_de_xuat_vnd"],
            "chi_phi_uoc_tinh_vnd": vpb["chi_phi_uoc_tinh_vnd"],
            "chenh_lech_chi_phi_so_voi_top1_vnd": cost_diff,
            "so_sanh": (
                f"{vpb['ma_san_pham']} ({vpb['ten_san_pham']}) xếp hạng #{rank_idx} ({vpb['diem']} điểm), "
                f"tài trợ {vpb['so_tien_de_xuat_vnd']:,.0f} VND với chi phí {vpb['chi_phi_uoc_tinh_vnd']:,.0f} VND "
                f"({cost_diff:+,.0f} VND so với gói đứng đầu {top['ma_san_pham']})."
            ),
            "dieu_kien_de_vpbank_tot_hon": (
                "VPBank trở thành lựa chọn ưu tiên hơn nếu doanh nghiệp muốn cấp hạn mức tuần hoàn linh hoạt "
                "dùng nhiều vòng trong 12 tháng mà không phải nộp từng bộ hóa đơn/đơn hàng lẻ, hoặc bổ sung "
                "tài sản bảo đảm để nâng trần hạn mức từ 2 tỷ lên tối đa 8 tỷ VND."
            ),
            "ly_do_dang_chan": None,
        }

    # Không có sản phẩm VPBank nào đủ điều kiện -> tìm gói VPBank gần nhất bị loại (ưu tiên P-VPB-REV)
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


def evaluate_case(bundle: Dict[str, Any], products: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Chạy toàn bộ động cơ tính toán cứng cho một hồ sơ SME."""
    case = bundle["case"]
    ledger = EvidenceLedger()

    # Bước 1 & 2: Dòng tiền 26 tuần, mức an toàn và nhu cầu vốn
    cf = compute_cashflow_and_need(case, bundle["weekly_cashflow"], ledger)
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
            case, prod, cf, bundle["sales_orders"], bundle["receivables"], ledger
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
        case, cf, bundle["receivables"], bundle["payables"], ledger
    )

    # Bước 5: Chốt mã quyết định (kể cả kiểm tra thiếu hụt cơ cấu)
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

        # Kiểm tra ghi đè thiếu hụt cơ cấu (biên LN gộp < chi phí VH/doanh thu trên 0.5 điểm % và nhu cầu > 1 tháng chi phí VH)
        gross_margin = float(case.get("loi_nhuan_gop_pct", 0))
        opex_ratio = float(case.get("chi_phi_van_hanh_tren_doanh_thu", 0))
        opex_month = float(case.get("chi_phi_van_hanh_thang_vnd", 0))
        if (opex_ratio - gross_margin) > 0.005 and need_vnd > opex_month:
            decision_code = "khong_nen_vay_thieu_hut_co_cau"

    # Bước 6: Mục 6.3 Phương án VPBank thay thế (nếu ca thị trường & top 1 không phải VPBank)
    vpbank_alt = build_vpbank_alternative_section_6_3(case, ranked_credit, rejected_products)

    return {
        "ho_so_an_danh": mask_pii_payload(case),
        "ma_quyet_dinh": decision_code,
        "tom_tat_dong_tien": {
            "tien_kha_dung_vnd": cf["tien_kha_dung_vnd"],
            "muc_an_toan_vnd": cf["muc_an_toan_vnd"],
            "so_du_thap_nhat_vnd": cf["so_du_thap_nhat_vnd"],
            "tuan_so_du_thap_nhat": cf["tuan_so_du_thap_nhat"],
            "tuan_am_dau_tien": cf["tuan_am_dau_tien"],
            "tuan_duoi_muc_an_toan_dau_tien": cf["tuan_duoi_muc_an_toan_dau_tien"],
            "nhu_cau_von_26_tuan_vnd": cf["nhu_cau_von_26_tuan_vnd"],
            "nhu_cau_von_13_tuan_vnd": cf["nhu_cau_von_13_tuan_vnd"],
            "thieu_hut_chi_o_tuan_14_den_26": cf["thieu_hut_chi_o_tuan_14_den_26"],
            "evidence": cf["evidence"],
        },
        "dong_tien_26_tuan": cf["series"],
        "phuong_an_tin_dung_xep_hang": ranked_credit,
        "phuong_an_phi_tin_dung": non_credit_options,
        "san_pham_bi_loai": rejected_products,
        "phuong_an_vpbank_thay_the_muc_6_3": vpbank_alt,
        "so_chung_cu": ledger.items,
    }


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
                    }
                    for p in out["phuong_an_tin_dung_xep_hang"]
                ],
                "phi_tin_dung": out["phuong_an_phi_tin_dung"],
                "vpbank_thay_the_muc_6_3": out["phuong_an_vpbank_thay_the_muc_6_3"],
            }, ensure_ascii=False, indent=2))
        except KeyError as e:
            print(e)
