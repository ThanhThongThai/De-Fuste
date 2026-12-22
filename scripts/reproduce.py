"""Reproduce the BRD examples on the original dataset. No state DB, credentials or network."""
from collections import Counter
from hashlib import sha256
from decimal import Decimal as D
from finance import engine as e
from finance import advisor


def bank_capacity(cases=60000, hourly=180000, capex=850, opex=240):
    """Illustrative economic value of recaptured time in million VND. No lending income."""
    adoption = [D('.2'), D('.5'), D('.8')]
    discount = [D('1.12') ** -k for k in range(1, 4)]
    cost = capex + opex * sum(discount)
    for minutes in [5, 10, 15]:
        hours = [D(cases) * a * minutes / 60 for a in adoption]
        pv = sum(h * hourly * d / e.M for h, d in zip(hours, discount))
        yield minutes, hours, cost, pv, pv - cost, (pv / cost - 1) * 100, cost * minutes / pv


def main():
    print('# Đối chiếu kết quả De Fuste\n')
    print('Chạy lại với Python 3.11 và tệp SQLite gốc. Không đọc điều chỉnh trong phiên cá nhân.\n')
    print('SHA-256 của dữ liệu gốc', sha256(e.DATA.read_bytes()).hexdigest(), end='\n\n')
    print('## Dữ liệu giả lập ngày 03/12/2026\n')
    counts = Counter()
    urgent_house = []
    for i in e.CASES:
        f = e.analysis(i)
        board = advisor.search(i)
        counts.update([f['cat']])
        reserve=(f['best'] or {}).get('reserve') or {}
        if f['house'] and f['first']==1 and reserve.get('gap') and not board['options']:
            x=next(iter(advisor.search(i,{'owner':1})['options']),None)
            urgent_house.append((i,reserve['gap'],x['debt'] if x else None))
        counts.update(dict(negative=int(bool(f['first'])), conflict=int(f['conflict']),
                           loss_flag=int(f['loss']), tested=board['tested'], feasible=int(bool(board['options']))))
    print(f"{len(e.CASES):,} hồ sơ, {len(e.PRODUCTS)} sản phẩm.".replace(',', '.'))
    for k, label in [('stable', 'Không cần thêm vốn'), ('soon', 'Cần vốn, chưa thuộc nhóm khẩn hoặc rủi ro'),
                     ('urgent', 'Khẩn ở tuần 1'), ('loss', 'Rủi ro cơ cấu hoặc không hồi phục')]:
        print(f'- {label} — {counts[k]} hồ sơ.')
    print(f"\nCác tập có thể giao nhau. Có {counts['negative']} hồ sơ có tuần âm, {counts['loss_flag']} hồ sơ vượt cả hai ngưỡng lỗ, {counts['conflict']} hồ sơ lệch tổng công nợ.")
    print(f"Ở giả định mặc định, {counts['tested']} tổ hợp được xét, {counts['feasible']} hồ sơ có ít nhất một tổ hợp giữ đệm, gồm cả trường hợp không cần vốn.\n")
    print('## Ca thứ tư SME1339 và các hộ thiếu chứng từ\n')
    households = {i: {d['ma_ho_so'] for d in e.DOCS[i] if d['trang_thai'] == 'thieu'}
                  for i in e.CASES if e.analysis(i)['house']}
    pair = {'sao_ke', 'bctc'}
    missing_both = [i for i, docs in households.items() if pair <= docs]
    print(f"Trong {len(households)} hộ, {sum(bool(d) for d in households.values())} hộ thiếu ít nhất một mục, "
          f"{sum(bool(d & pair) for d in households.values())} hộ thiếu sao kê hoặc báo cáo tài chính, "
          f"{len(missing_both)} hộ thiếu cả hai. Trong nhóm cuối có "
          f"{sum(bool(e.analysis(i)['first']) for i in missing_both)} hộ có tuần âm.\n")
    for i in missing_both:
        row = e.CASES[i]
        print(f"- {i} · {row['so_thang_hoat_dong']} tháng hoạt động, {row['so_nhan_su']} nhân sự, "
              f"{e.analysis(i)['negative']} tuần âm.")
    print('\n## Kiểm tra bổ sung về đệm, gồm cả ca cũ SME1333\n')
    print('Các hồ sơ dưới đệm sau phí, có sản phẩm đủ mức nhưng chưa có tổ hợp giữ đệm ở mặc định.')
    for case,gap,loan in urgent_house:
        print(f"- {case} · hụt {e.money(gap)}. Thử vốn chủ tối đa 1 triệu đồng · "
              +('khoản vay trong tổ hợp '+e.money(loan) if loan is not None else 'chưa có tổ hợp phù hợp'))
    print('## Dự báo và giả định đệm\n')
    print('Đơn vị đồng. Số tuần âm đếm tất cả các tuần có số dư cuối tuần nhỏ hơn 0. Ba cột cuối là nhu cầu làm tròn khi đổi số ngày đệm, giữ sàn 30 triệu.\n')
    print('| Hồ sơ | Âm từ | Số tuần âm | Số dư thấp nhất | Đệm 14 ngày | 7 ngày | 14 ngày | 21 ngày |')
    print('|---|---:|---:|---:|---:|---:|---:|---:|')
    for i in ['SME0009','SME1091','SME0007','SME1339','SME1333','SME0024']:
        f = e.analysis(i)
        def need(days):
            cushion = max(30*e.M, int(round(days/30*f['opex'], -3)))
            return e.forecast(f['open'], f['flow'], f['expense'], cushion)['need']
        assert need(14) == f['need']
        vals = [i, f['first'] or 'Không', f['negative'], *map(e.money, [f['minimum'], f['buffer'], need(7), need(14), need(21)])]
        print('| ' + ' | '.join(map(str, vals)) + ' |')
    print('\n## So sánh phạm vi và rủi ro\n')
    for i in ('SME0009','SME1091','SME0007','SME1339','SME1333'):
        f = e.analysis(i)
        print('###', i, end='\n\n')
        print(' '.join(v for v in [f['decision'], f['comparison']] if v), end='\n\n')
        if f['best']:
            print('Sản phẩm vượt bộ lọc hồ sơ, giả định dùng tối đa phần còn thiếu. Chi phí của khoản nhỏ hơn nhu cầu chỉ phản ánh phần được tài trợ.\n')
            for p in f['products']:
                if p['ok'] and p['cost'] is not None:
                    print(f"- {p['code']} — {e.money(p['amount'])} trong {p['days']} ngày, chi phí {e.money(p['cost'])}.")
        b = advisor.finish(i, advisor.search(i), [])
        print(f"\nCó {b['valid']}/{b['tested']} tổ hợp duy trì đệm.")
        if b['best']:
            x=b['best']
            print(f"Mức chi phí thấp nhất trong các tổ hợp đã thử là {e.money(x['total'])}, giãn chi {x['days']} ngày, thu trước {e.money(x['face'])}, vay {e.money(x['debt'])}.")
            if b['joint']:
                j=b['joint']
                print(f"\n{j['title']}. Hụt đệm {e.money(j['gap'])} ở tuần {j['week']}.")
        print()
    print('## Giá trị thời gian có thể tái sử dụng, giả định của nhóm\n')
    print('60.000 hồ sơ mỗi năm, 180.000 đ/giờ, đầu tư ban đầu 850 triệu và vận hành 240 triệu mỗi năm. Tỷ lệ sử dụng 20%, 50%, 80%. Chiết khấu 12% cuối năm. Đơn vị tiền trong bảng là triệu đồng. Không tính doanh thu tín dụng.\n')
    print('| Phút tiết kiệm/ca | Giờ từng năm | Giá trị hiện tại chi phí | Giá trị hiện tại lợi ích | Giá trị ròng | ROI |')
    print('|---:|---|---:|---:|---:|---:|')
    for m, hours, cost, benefit, net, roi, breakeven in bank_capacity():
        row = f"| {m} | {' / '.join(str(int(x)) for x in hours)} | {cost:.1f} | {benefit:.1f} | {net:.1f} | {roi:.1f}% |"
        print(row.replace('.', ','))
    print(f"\nHòa vốn khi tiết kiệm {breakeven:.2f} phút mỗi ca và toàn bộ thời gian tiết kiệm được dùng cho công việc có giá trị tương đương.".replace('.', ',', 1))


if __name__=='__main__':
    main()
