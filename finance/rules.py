"""Phụ lục A. Tách điều kiện loại ra khỏi quy tắc xếp hạng."""
def in_scope(case, product):
    if case["pham_vi_tu_van"] == "thi_truong":
        return product["pham_vi"] == "thi_truong"
    if case["pham_vi_tu_van"] == "chi_vpbank":
        return product["nha_cung_cap"] == "VPBank"
    raise ValueError("Phạm vi không hợp lệ")


def conditions(c, p):
    """Liệt kê các điều kiện chặn, độc lập với việc chọn lý do hiển thị."""
    def n(key):
        return int(c[key])

    def bound(key):
        return int(p[key])

    code = p["ma_san_pham"]
    source = p["nguon_tai_san"]
    hard = c["loai_tsbd"] in {"bat_dong_san", "may_moc", "so_tiet_kiem"}
    inventory = hard or c["loai_tsbd"] == "hang_ton"
    target = "ho_kinh_doanh" if c["loai_hinh"] == "Hộ kinh doanh" else "doanh_nghiep"
    if not in_scope(c, p):
        yield 1, "Ngoài phạm vi tư vấn"
    if p["doi_tuong"] not in ("all", target):
        yield 1, ("Sản phẩm chỉ dành cho hộ kinh doanh" if p["doi_tuong"] == "ho_kinh_doanh"
                  else "Sản phẩm chỉ dành cho doanh nghiệp")
    if n("no_qua_han"):
        yield 2, "Đang có nợ quá hạn - kênh không nhận hồ sơ mới"
    if n("nhom_no_cic") > bound("cic_toi_da"):
        yield 2, f"Nhóm nợ CIC {c['nhom_no_cic']} vượt trần {p['cic_toi_da']}"
    if n("so_thang_hoat_dong") < bound("so_thang_hoat_dong_toi_thieu"):
        yield 3, "Chưa đủ số tháng hoạt động"
    if n("so_nam_hoat_dong") < bound("so_nam_hoat_dong_toi_thieu"):
        yield 3, "Chưa đủ số năm hoạt động"
    if n("doanh_thu_12_thang_vnd") < bound("doanh_thu_toi_thieu_vnd"):
        yield 4, "Doanh thu 12 tháng dưới mức tối thiểu"
    if p["nganh_ap_dung"] != "all" and c["ma_nganh"] not in p["nganh_ap_dung"].split("|"):
        yield 5, "Sản phẩm không áp dụng cho ngành này"
    if code == "P-VPB-OD-HDDT" and not n("co_hoa_don_dien_tu"):
        yield 6, "Chưa dùng hóa đơn điện tử"
    if code == "P-VPB-LIMIT" and c["ngan_hang_chinh"] != "VPBank":
        yield 6, "Ngân hàng chính không phải VPBank"
    if bound("yeu_cau_chuong_trinh_scf") and not n("co_chuong_trinh_chuoi"):
        yield 7, "Người mua chưa mở chương trình tài trợ chuỗi"
    req = p["yeu_cau_tsbd"]
    if req == "cung" and not hard:
        yield 8, "Thiếu tài sản bảo đảm cứng"
    if req == "hang_ton" and not inventory:
        yield 8, "Không có hàng tồn hoặc tài sản mà sản phẩm nhận"
    if req == "dat_nong_nghiep" and c["loai_tsbd"] not in {"dat_nong_nghiep", "kho_nong_san"}:
        yield 8, "Thiếu tài sản nông nghiệp"

    missing = "Không có nguồn tài trợ phù hợp với sản phẩm"
    mapping = {
        "tsbd_cung": "gia_tri_tsbd_vnd", "hang_ton_hoac_tsbd": "gia_tri_tsbd_vnd",
        "nong_san": "gia_tri_tsbd_vnd", "han_muc_hien_huu": "han_muc_chua_dung_vnd",
        "khoan_phai_thu": "cong_no_xac_nhan_vnd", "chuoi_cung_ung": "cong_no_xac_nhan_vnd",
        "don_hang": "chi_phi_don_hang_vnd", "chung_tu_xuat": "chung_tu_xuat_vnd",
        "san_tmdt": "doanh_thu_san_cho_ve_vnd",
    }
    if source in mapping and n(mapping[source]) <= 0:
        yield 9, missing
    if n("doanh_thu_san_cho_ve_vnd") > 0:
        if source == "tin_chap":
            yield 9, "Doanh thu sàn đang bị giữ nên dùng kênh ứng doanh thu sàn, không dùng tín chấp chung"
        if source == "khoan_phai_thu" and p["nhom"] == "bao_thanh_toan":
            yield 9, missing
    good = n("nhom_no_cic") == 1 and n("doanh_thu_12_thang_vnd") >= 20_000_000_000
    if code == "P-VPB-REV" and not (inventory or good):
        yield 10, missing  # Cách diễn đạt chung của CSV mẫu.


def evaluate(c, p, appendix_order):
    blocked = list(conditions(c, p))
    if not blocked:
        return 1, "Đạt điều kiện hồ sơ"
    # Quy ước nêu lý do theo CSV công khai. Không thay đổi điều kiện loại.
    if not appendix_order and p["nguon_tai_san"] == "tin_chap" and int(c["doanh_thu_san_cho_ve_vnd"]) > 0:
        blocked.sort(key=lambda e: {1: 0, 9: 1}.get(e[0], 2))
    return 0, blocked[0][1]


