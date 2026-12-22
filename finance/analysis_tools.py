"""Allowlisted, case-bound financial workflows. The model never supplies an ID or amount."""
from finance import engine as e

ROUTES = {
    'forecast_collections': 'Dự báo 26 tuần và đo mức tập trung vào khoản phải thu lớn nhất.',
    'forecast_payments': 'Dự báo 26 tuần và kiểm tra áp lực chi trong tuần có tổng chi cao nhất.',
    'forecast_operations': 'Dự báo 26 tuần và kiểm tra biên gộp so với chi phí vận hành.',
}

FUNCTIONS = [
    dict(type='function', name=name, description=description, strict=True,
         parameters=dict(type='object',properties={},required=[],additionalProperties=False))
    for name,description in ROUTES.items()
]

INSTRUCTIONS = """Bạn là Agent hỗ trợ chuyên viên ngân hàng. Chọn đúng một công cụ để bắt đầu
phân tích hồ sơ giả lập. Ưu tiên kiểm tra hoạt động nếu biên gộp thấp hơn tỷ lệ chi phí vận hành,
khoản phải thu nếu có công nợ xác nhận đáng chú ý, hoặc lịch chi nếu cần kiểm tra áp lực thanh toán.
Không chọn công nợ nếu không có khoản phải thu. previous_tool là góc nhìn lần trước, chỉ đổi khi
dữ kiện hỗ trợ một góc nhìn khác. Mỗi công cụ sẽ tính dòng tiền, sau đó hệ thống thực hiện các
bước đối chiếu và so sánh vốn bắt buộc. Không tự tính, không quyết định cấp tín dụng."""

def inputs(i,st):
    c=e.CASES[i]
    previous=((st.get('run') or {}).get('diagnostic') or {}).get('name')
    return dict(scope=c['pham_vi_tu_van'],opening=int(c['tien_kha_dung_vnd']),
                gross_margin=float(c['loi_nhuan_gop_pct']),
                operating_expense_ratio=float(c['chi_phi_van_hanh_tren_doanh_thu']),
                confirmed=int(c['cong_no_xac_nhan_vnd']),receivable_count=len(e.AR[i]),
                payable_count=len(e.AP[i]),previous_tool=previous if previous in ROUTES else None)

def local_route(payload):
    if payload['gross_margin']<payload['operating_expense_ratio']:return 'forecast_operations'
    if payload['receivable_count'] and payload['confirmed']:return 'forecast_collections'
    return 'forecast_payments'

def validate(name,payload):
    if name not in ROUTES or name=='forecast_collections' and not payload['receivable_count']:
        raise ValueError('Invalid tool')
    return dict(name=name)

def execute(i,route):
    name=route['name']
    if name not in ROUTES:raise ValueError('Công cụ không hợp lệ.')
    f=e.compute_forecast(i)
    if name=='forecast_collections':
        invoices=e.AR[i]
        largest=max(row['v'] for row in invoices)
        total=sum(row['v'] for row in invoices)
        metrics=dict(largest=largest,total=total)
        text=f"Khoản phải thu lớn nhất là {e.money(largest)} trong tổng số {e.money(total)}. Cần kiểm tra ngày thực thu."
    elif name=='forecast_operations':
        c=e.CASES[i]
        margin=float(c['loi_nhuan_gop_pct'])
        expense=float(c['chi_phi_van_hanh_tren_doanh_thu'])
        metrics=dict(gross_margin=margin,expense_ratio=expense)
        text=f"Biên gộp {e.pct(margin)}, chi phí vận hành bằng {e.pct(expense)} doanh thu."
    else:
        peak=max(f['expense'])
        j=f['expense'].index(peak)
        metrics=dict(week=j+1,expense=peak,inflow=f['flow'][j])
        text=f"Tuần {j+1} có mức chi cao nhất, {e.money(peak)} so với khoản thu {e.money(f['flow'][j])} cùng tuần."
    return f,dict(name=name,mode=route['mode'],description=ROUTES[name],metrics=metrics,text=text)
