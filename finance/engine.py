"""De Fuste · calculations in integer VND. The source is read-only. Sandbox entries are applied in memory."""
import os
import sqlite3
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal as D, ROUND_HALF_UP
from functools import lru_cache,wraps
from hashlib import sha256
from threading import RLock
from pathlib import Path
from finance.rules import in_scope, conditions, evaluate

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("VK_DATA", ROOT/"data/working_capital.sqlite")).resolve()
LOCK=RLock()
def synchronized(fn):
    @wraps(fn)
    def inner(*args,**kwargs):
        with LOCK:return fn(*args,**kwargs)
    return inner

M = 1_000_000
DAY = date.fromisoformat
def rounded(v):
    return int(D(v).quantize(D("1"), rounding=ROUND_HALF_UP))
def money(v):
    return f"{int(v):,}".replace(",", ".") + " đ"
def vn(d):
    return DAY(d).strftime("%d/%m/%Y") if d else "chưa xác định"
def pct(v):
    return f"{float(v)*100:.3f}".rstrip("0").rstrip(".").replace(".",",")+"%"

TABLES=('CASES','PRODUCTS','WEEKS','DOCS','AR','AP','ORDERS','MONTH','LINKS')
ADJUSTMENTS={}

def bank_fingerprints(db, cases):
    """Return only per-case digests. Bank evidence is not an extra forecast entry."""
    out={i:dict(accounts=None,transactions=None) for i in cases}
    # Canonical row order detects edits/deletions as well as inserts. Only fields
    # used for reconciliation or historical capacity matter, not bank display
    # names, free-form transaction notes, or account numbers. No raw rows persist.
    accounts=defaultdict(sha256)
    account_ids=set()
    for row in db.execute("""SELECT sme_id,account_id,ngay_dau_ky,ngay_sao_ke,loai_tien,ty_gia_quy_doi_minh_hoa,
            so_du_dau_ky_vnd,so_du_so_sach_vnd,so_du_kha_dung_vnd,giao_dich_cho_xu_ly_vnd
            FROM bank_accounts ORDER BY sme_id,account_id"""):
        i,account,start,end,currency,fx,opening,*amounts=row
        if i not in out or not (account or '').strip() or account in account_ids:
            raise ValueError('Invalid bank account ID')
        account_ids.add(account)
        if (not currency or len(currency)!=3 or not currency.isascii() or
                not currency.isalpha() or not currency.isupper()):
            raise ValueError('Invalid account currency')
        if fx and (not D(fx).is_finite() or D(fx)<=0):
            raise ValueError('Invalid conversion rate')
        # Supplementary currency accounts may omit both opening fields.
        statement=DAY(end)
        if statement.isoformat()!=end or (start and DAY(start)>statement):
            raise ValueError('Invalid account statement')
        initial=int(opening) if opening else None
        accounts[i].update(repr((account,start,end,currency,fx,initial,*map(int,amounts))).encode())
    for i,stamp in accounts.items():
        out[i]['accounts']=stamp.hexdigest()

    # Stream groups via the SME index and sort just one profile's entries at a
    # time. JSON escapes embedded line breaks. Reject ambiguous ownership and
    # duplicate transaction IDs within a statement, not equal-value transfers.
    for i,payload,invalid in db.execute("""
            SELECT sme_id,
                group_concat(json_array(txn_id,account_id,ngay,huong,so_tien_vnd,loai,doi_tac,trang_thai),char(10)),
                count(*)<>count(DISTINCT txn_id) OR max(
                    trim(txn_id)='' OR account_id IS NULL OR
                    (sme_id,account_id) NOT IN (SELECT sme_id,account_id FROM bank_accounts) OR
                    ngay IS NULL OR ngay IS NOT date(ngay,'+0 days') OR
                    so_tien_vnd IS NULL OR so_tien_vnd='' OR so_tien_vnd GLOB '*[^0-9]*')
            FROM bank_transactions GROUP BY sme_id"""):
        if invalid:raise ValueError('Invalid transaction')
        canonical='\n'.join(sorted(payload.split('\n')))
        out[i]['transactions']=sha256(canonical.encode()).hexdigest()
    return out

def load_snapshot(*, include_bank=False):
    db=sqlite3.connect(DATA.as_uri()+"?mode=ro",uri=True,timeout=2)
    db.row_factory=sqlite3.Row
    def rows(sql):
        return (dict(r) for r in db.execute(sql))
    def by_sme(sql):
        out=defaultdict(list)
        for r in rows(sql):
            out[r.pop("sme_id")].append(r)
        return out
    try:
        db.execute("BEGIN")
        CASES={r["sme_id"]:r for r in rows("select * from working_capital_cases")}
        PRODUCTS={r["ma_san_pham"]:r for r in rows("select * from financing_products")}
        WEEKS=by_sme("select sme_id,tuan,ngay_bat_dau,ngay_ket_thuc,thu_ky_vong_vnd,chi_ky_vong_vnd from weekly_cashflow_forecast order by sme_id,cast(tuan as integer)")
        DOCS=by_sme("select sme_id,ma_ho_so,ten_ho_so,trang_thai from credit_file_items")
        AR=by_sme("select sme_id,ngay_thu_du_kien d,con_lai_vnd+0 v,xac_nhan_cong_no+0 ok from accounts_receivable where con_lai_vnd+0>0 order by con_lai_vnd+0 desc,invoice_id")
        AP=by_sme("select sme_id,han_thanh_toan d,con_lai_vnd+0 v from accounts_payable where con_lai_vnd+0>0 order by con_lai_vnd+0 desc,bill_id")
        ORDERS=by_sme("select sme_id,ngay_thu_tien_du_kien d,gia_tri_hop_dong_vnd-da_tam_ung_vnd v from sales_orders order by v desc")
        MONTH=by_sme("select sme_id,thang,ebitda_vnd+0 v from monthly_financials order by thang")
        # Presence in the synthetic export is evidence only in the positive direction.
        LINKS={r['sme_id']:True for r in rows("select distinct sme_id from bank_accounts where ngan_hang='VPBank'")}
        tables=locals()
        snapshot={k:tables[k] for k in TABLES}
        if include_bank:
            snapshot['BANK']=bank_fingerprints(db,CASES)
        return snapshot
    finally:
        db.close()

globals().update(load_snapshot())

def invalidate():
    summary.__wrapped__.cache_clear()
    analysis.__wrapped__.cache_clear()

def install(data):
    # Keep identities for modules which import the dictionaries directly.
    for k in TABLES:
        table=globals()[k]
        table.clear()
        table.update(data[k])
    invalidate()
    _screens.clear()

ALIASES={'SME1339':'Dịch vụ Bình Minh','SME0009':'Phân phối An Phát','SME1091':'Cơ khí Ánh Dương','SME1333':'Vận tải Gia An','SME0007':'Logistics Đông Á'}

def forecast(opening, inflow, outflow, buffer):
    return _balances(opening,inflow,outflow,buffer)

def _balances(opening,inflow,outflow,buffer):
    if len(inflow)!=26 or len(outflow)!=26:
        raise ValueError("Cần đủ 26 tuần.")
    bal=opening
    cash=[]
    for x,y in zip(inflow,outflow):
        bal+=x-y
        cash.append(bal)
    low=min(cash)
    first=next((n for n,v in enumerate(cash,1) if v<0),None)
    back=next((n for n,v in enumerate(cash,1) if first and n>first and v>=0),None)
    need=max(0,(buffer-low+M-1)//M*M)
    return dict(cash=cash,first=first,low=cash.index(low)+1,minimum=low,back=back,
                negative=sum(x<0 for x in cash),deficit=max(0,-low),need=need)

@synchronized
@lru_cache(maxsize=1600)
def summary(i):
    return compute_forecast(i)

def profile(i):
    """Identity and source fields only. Never score, project or quote on open."""
    c=CASES[i]
    house=c['loai_hinh']=='Hộ kinh doanh'
    return dict(id=i,name=ALIASES.get(i,('Hộ kinh doanh ' if house else 'Doanh nghiệp ')+i[3:]),
                industry=c['nganh'],house=house,scope=c['pham_vi_tu_van'],
                open=int(c['tien_kha_dung_vnd']),asof=c['ngay_danh_gia'],date=c['ngay_chi_trong_yeu'],
                weeks=len(WEEKS[i]),receivables=len(AR[i]),payables=len(AP[i]))

@synchronized
def compute_forecast(i):
    """Rebuild directly from source rows for an explicit run."""
    return dict(**_projection(i,ADJUSTMENTS.get(i,())),**profile(i))

def _projection(i,changes):
    """One cash-flow calculation for both screening and explicit analysis."""
    c=CASES[i]
    if [int(x['tuan']) for x in WEEKS[i]]!=list(range(1,27)):
        raise ValueError("Kỳ dự báo bị thiếu hoặc trùng.")
    flow=[int(x['thu_ky_vong_vnd']) for x in WEEKS[i]]
    expense=[int(x['chi_ky_vong_vnd']) for x in WEEKS[i]]
    for x in changes:
        values=flow if x['kind']=='income' else expense
        values[x['week']-1]+=x['amount']*M
    initial=int(c["tien_kha_dung_vnd"])
    buffer=max(30*M,int(round(14/30*int(c['chi_phi_van_hanh_thang_vnd']),-3)))
    f=_balances(initial,flow,expense,buffer)
    loss=D(c['chi_phi_van_hanh_tren_doanh_thu'])-D(c['loi_nhuan_gop_pct'])>D('0.005') and f['need']>int(c['chi_phi_van_hanh_thang_vnd'])
    cat='stable' if not f['need'] else 'loss' if loss or (f['first'] and not f['back']) else 'urgent' if f['first']==1 else 'soon'
    return dict(**f,flow=flow,expense=expense,buffer=buffer,cat=cat,loss=loss)

# One compact projection per case, cleared on source replacement. Never reused
# by full analysis, product selection, customer views, drafting or approval.
_screens={}

@synchronized
def screen_cash(i,changes):
    key=tuple((x['kind'],x['week'],x['amount']) for x in changes)
    cached=_screens.get(i)
    if cached is None or cached[0]!=key:
        f=_projection(i,changes)
        summary_fields={k:f[k] for k in ('first','negative','cat','need','deficit','buffer')}
        _screens[i]=(key,dict(summary_fields,asof=CASES[i]['ngay_danh_gia']))
    return _screens[i][1].copy()

@synchronized
def forget_screen(i):
    _screens.pop(i,None)

@synchronized
def sync_adjustments(i,entries):
    """An RM on a second application process may have changed this case."""
    if ADJUSTMENTS.get(i,[])==entries:return
    if entries:ADJUSTMENTS[i]=entries.copy()
    else:ADJUSTMENTS.pop(i,None)
    forget_screen(i)
    invalidate()

def week_of(i,d):
    return next((k for k,x in enumerate(WEEKS[i],1) if x["ngay_bat_dau"]<=d<=x["ngay_ket_thuc"]),None)

@synchronized
def week_fact(i,w,*,facts=None):
    if not 1<=w<=26:
        raise ValueError('Chỉ có tuần 1 đến tuần 26.')
    f=facts if facts is not None else summary(i)
    j=w-1
    r=WEEKS[i][j]
    return dict(week=w,start=r['ngay_bat_dau'],end=r['ngay_ket_thuc'],opening=f['cash'][j-1] if j else f['open'],
                inflow=f['flow'][j],outflow=f['expense'][j],closing=f['cash'][j])

def attach_sources(i,f=None):
    if f is None:f=summary(i)
    c=CASES[i]
    confirmed=int(c["cong_no_xac_nhan_vnd"])
    invoices=[dict(x,label=f"HĐ_{k:02}") for k,x in enumerate(AR[i],1)]
    total=sum(x["v"] for x in invoices if x["ok"])
    match=next((x for x in invoices if x["ok"] and x["v"]==confirmed and week_of(i,x['d'])==f['back'] and f['back']),None)
    named=match
    if f['back'] and not named:
        for group,prefix in [(ORDERS[i],'ĐH'),(invoices,'HĐ')]:
            named=next((dict(x,label=x.get('label',f'{prefix}_{k:02}')) for k,x in enumerate(group,1)
                        if week_of(i,x['d'])==f['back'] and x['v']>=f['need']),None)
            if named:break
        d=c['ngay_thu_vu_du_kien']
        if not named and d and week_of(i,d)==f['back']:
            named=dict(label="Vụ mùa",d=d,v=0)
    return dict(confirmed=confirmed,confirmedTotal=total,count=sum(1 for x in invoices if x['ok']),
        ar=sum(x['v'] for x in invoices),ap=sum(x['v'] for x in AP[i]),invoice=match,
        conflict=confirmed!=total,source=named,arRows=invoices[:6],apRows=AP[i][:6],
        critical=sum(x['v'] for x in AP[i] if x['d']==f['date']),ebitda=sum(x['v'] for x in MONTH[i]),
        lossMonths=sum(x['v']<0 for x in MONTH[i]),limit=int(c['han_muc_chua_dung_vnd']),
        debt=int(c['du_no_hien_huu_vnd']),opex=int(c['chi_phi_van_hanh_thang_vnd']),cic=int(c['nhom_no_cic']),
        grossMargin=float(c['loi_nhuan_gop_pct']),opexRatio=float(c['chi_phi_van_hanh_tren_doanh_thu']))

COLLATERAL={'khong':'Không yêu cầu TSĐB','tuy_chon':'Tùy điều kiện','cung':'Tài sản cứng','hang_ton':'Hàng tồn hoặc tài sản cứng','dat_nong_nghiep':'Tài sản nông nghiệp'}
ASSETS={'tsbd_cung':'gia_tri_tsbd_vnd','hang_ton_hoac_tsbd':'gia_tri_tsbd_vnd','nong_san':'gia_tri_tsbd_vnd',
        'han_muc_hien_huu':'han_muc_chua_dung_vnd','khoan_phai_thu':'cong_no_xac_nhan_vnd','chuoi_cung_ung':'cong_no_xac_nhan_vnd',
        'don_hang':'chi_phi_don_hang_vnd','chung_tu_xuat':'chung_tu_xuat_vnd','san_tmdt':'doanh_thu_san_cho_ve_vnd'}
PROOF={'tsbd_cung':'Chứng từ sở hữu, định giá tài sản','hang_ton_hoac_tsbd':'Bảng kê tồn kho hoặc hồ sơ tài sản',
       'khoan_phai_thu':'Hóa đơn, xác nhận công nợ của bên mua','chuoi_cung_ung':'Hợp đồng chuỗi, xác nhận bên mua',
       'han_muc_hien_huu':'Hợp đồng hạn mức, chứng từ sử dụng vốn','don_hang':'Hợp đồng, dự toán thực hiện',
       'nong_san':'Chứng từ đất hoặc kho, lịch thu vụ','chung_tu_xuat':'Bộ chứng từ xuất khẩu','san_tmdt':'Sao kê doanh thu sàn'}
def annual_rate(c,p):
    if p["nguon_tai_san"]=="han_muc_hien_huu":
        return D(c["lai_suat_han_muc_hien_huu"])
    f=D(['0','.15','.55','.85','1','1'][int(c['nhom_no_cic'])])
    if int(c['so_thang_hoat_dong'])<36:f=min(1,f+D('.10'))
    a,b=D(p['lai_suat_nam_toi_thieu']),D(p['lai_suat_nam_toi_da'])
    return (a+(b-a)*f).quantize(D('.0001'),rounding=ROUND_HALF_UP)

def product_conditions(c, p):
    """Preserve the practice-set reasons and explain the separate VPBank gate."""
    result = []
    for number, reason in conditions(c, p):
        row = dict(number=number, reason=reason)
        if number == 10 and p['ma_san_pham'] == 'P-VPB-REV':
            row['detail'] = ('Chưa có tài sản bảo đảm cứng hoặc hàng tồn kho phù hợp. '
                             'Nếu thiếu các tài sản này, cần đồng thời có CIC nhóm 1 '
                             'và doanh thu 12 tháng từ 20 tỷ đồng.')
        result.append(row)
    return result


def quote(i,c,f,p):
    code=p['ma_san_pham']
    ok,reason=evaluate(c,p,False)
    src=p['nguon_tai_san']
    cap=int(p['han_muc_toi_da_vnd'])
    if src in ASSETS:
        base=int(D(c[ASSETS[src]])*D(p['ty_le_ung_truoc']))
        cap=min(base,cap) if cap else base
    if code=='P-VPB-REV' and c['loai_tsbd'] not in ('bat_dong_san','may_moc','so_tiet_kiem','hang_ton'):
        cap=min(cap,2_000*M)
    amount=min(cap,f['need']) if ok else 0
    start=DAY(f['asof'])
    due=DAY(f["date"]) if f["date"] else DAY(WEEKS[i][(f['first'] or f['low'])-1]['ngay_bat_dau'])
    ready=start+timedelta(days=int(p["so_ngay_giai_ngan"]))
    # Compare earliest availability. For invoice financing draw just before the payment.
    draw=max(ready,due-timedelta(days=1)) if src in ('khoan_phai_thu','chuoi_cung_ung') else ready
    repay=DAY(f['source']['d']) if f['source'] else DAY(WEEKS[i][f['back']-1]['ngay_bat_dau']) if f['back'] else None
    days=(repay-draw).days if repay else 0
    rate,fee=annual_rate(c,p),D(p['phi_khoan_vay_pct'])
    cost=rounded(amount*(rate*days/365+fee)) if amount and days>0 else None
    issues=[]
    if not ok:issues.append(reason)
    if ok and f['need']:
        if cap<f['need']:issues.append('Thiếu '+money(f['need']-cap))
        if draw>due:issues.append('Trễ ngày chi')
        if not repay or days<=0:issues.append('Chưa có kỳ trả khả thi')
        if days>int(p['ky_han_toi_da_ngay']):issues.append('Vượt kỳ hạn tối đa')
    reserve=None
    if ok and amount and not issues and not f['loss']:
        a,b=week_of(i,str(draw)),week_of(i,str(repay))
        if a and b:
            balances=[v+(amount if w>=a else 0)-(amount+cost if w>=b else 0)
                      for w,v in enumerate(f['cash'],1)]
            low=min(balances)
            reserve=dict(minimum=low,week=balances.index(low)+1,gap=max(0,f['buffer']-low))
    return dict(reserve=reserve,code=code,bank=p['nha_cung_cap'],product=p['ten_san_pham'],ok=bool(ok),reason=reason,
        conditions=product_conditions(c,p),cap=cap,amount=amount,cost=cost,
        draw=str(draw),repay=str(repay) if repay else None,days=days,daysMax=int(p['ky_han_toi_da_ngay']),
        lag=int(p['so_ngay_giai_ngan']),rate=float(rate),fee=float(fee),issues=issues,
        fastEnough=ready<=due,proof=('Hóa đơn điện tử, chứng từ thanh toán và sao kê đối chiếu' if code=='P-VPB-OD-HDDT'
            else PROOF.get(src,'Hồ sơ tài chính và chứng từ mục đích vay')),
        collateral=COLLATERAL.get(p['yeu_cau_tsbd'],p['yeu_cau_tsbd']),src=src,
        fit=bool(ok and amount and not issues and not f['loss']))

def narrative(f):
    best=f['best']
    if not f['need']:return 'Chưa cần bổ sung vốn. Theo dõi lại nếu lịch thu chi thay đổi.'
    if f['loss']:return 'Chưa nên vay để bù lỗ. Rà soát biên gộp, chi phí và phương án thu hồi công nợ trước khi đánh giá lại.'
    if not f['back']:return 'Chưa thấy số dư phục hồi trong kỳ. Chưa đề xuất vay, cần kiểm tra khả năng hoàn trả.'
    if not best:return 'Chưa có sản phẩm đáp ứng đủ số tiền và thời hạn. Thử giãn chi hoặc bổ sung vốn chủ.'
    reserve=best['reserve']
    if reserve and reserve['gap']:
        return (f"Chưa chốt vay. Nếu chỉ dùng {best['code']} và trả gốc, phí cuối kỳ, số dư thấp nhất "
                f"là {money(reserve['minimum'])} ở tuần {reserve['week']}, hụt {money(reserve['gap'])} so với đệm. "
                + ("Chưa xác định nguồn trả. " if not f['source'] else "")
                + "Xác minh lịch thu và thử bổ sung vốn chủ hoặc giãn chi.")
    if not f['source']:return 'Chưa chốt vay. Khoản thu tuần '+str(f['back'])+' chưa có hóa đơn, đơn hàng hoặc vụ mùa đủ căn cứ để làm nguồn trả nợ.'
    if f['source'].get('ok') == 0:
        return (f"Chưa chốt vay. {f['source']['label']} là khoản thu dự kiến, chưa xác nhận công nợ. "
                "Cần đối chiếu số tiền và ngày thực thu với bên mua.")
    if f['conflict']:return 'Đối chiếu phạm vi công nợ với bên mua trước khi đề xuất. Ưu tiên thu sớm nếu tổng chi phí thấp hơn.'
    if f['source']['v']<best['amount']+best['cost']:return 'Chưa xác minh đủ nguồn trả cả gốc và chi phí. Cần bổ sung bằng chứng trước khi vay.'
    return 'Có thể cân nhắc '+best['code']+' nếu xác nhận đủ nguồn trả và chứng từ. So sánh với thương lượng giãn chi trước khi quyết định.'

@synchronized
@lru_cache(maxsize=512)
def analysis(i):
    return compute_analysis(i,summary(i))

@synchronized
def compute_analysis(i,forecast_data):
    c=CASES[i]
    f={**forecast_data,**attach_sources(i,forecast_data)}
    products=[quote(i,c,f,p) for p in PRODUCTS.values() if in_scope(c,p)]
    products.sort(key=lambda q:(not q['fit'],not q['ok'],len(q['issues']),-q['amount'],q['cost'] if q['cost'] is not None else 10**16,q['lag']))
    best=next((p for p in products if p['fit']),None)
    vp=next((p for p in products if p['bank']=='VPBank'),None)
    f.update(products=products,best=best,vp=vp)
    f['decision']=narrative(f)
    f['comparison']=''
    if f['scope']=='thi_truong' and vp and (not best or best['bank']!='VPBank'):
        if best and vp['fit']:
            delta=vp['cost']-best['cost']
            f['comparison']=f"{vp['code']} chênh {money(delta)} so với {best['code']}. "+(
                'Cần giảm tổng chi phí nhiều hơn mức chênh để rẻ hơn, nếu các điều kiện còn lại giữ nguyên.' if delta>0 else 'Cân nhắc theo thời điểm nhận tiền và yêu cầu hồ sơ khi chi phí ngang nhau.')
            reserve=vp.get('reserve')
            if reserve and reserve['gap']:
                f['comparison']+=(f" Sau khi tính cả gốc và chi phí, {vp['code']} còn hụt "
                                  f"{money(reserve['gap'])} so với đệm ở tuần {reserve['week']}. "
                                  "Cần tính lại dòng tiền trước khi chọn.")
        else:
            f['comparison']=vp['code']+' · '+('; '.join(vp['issues']) or 'Chưa cần vay hoặc chưa có nguồn trả phù hợp.')
            for condition in vp['conditions']:
                if condition.get('detail'):
                    f['comparison']+=f". Điều kiện {condition['number']}. {condition['detail']}"
    return f

@synchronized
def scenario(i,kind,value,*,facts=None):
    f=facts if facts is not None else analysis(i)
    inc=f['flow'].copy()
    out=f['expense'].copy()
    desc=''
    if kind in ('delay','short'):
        if not f['back']:raise ValueError('Chưa có tuần phục hồi để thử kịch bản thu tiền.')
        j=f['back']-1
        amount=f['invoice']['v'] if f['invoice'] else inc[j]
        desc=('Hóa đơn '+f['invoice']['label'] if f['invoice'] else 'Tổng thu tuần '+str(j+1))+' · '+money(amount)
        if kind=='delay' and 1<=value<=26:
            inc[j]-=amount
            if j+value<26:inc[j+value]+=amount
            desc+=' · trễ '+str(value)+' tuần'
        elif kind=='short' and 0<=value<=100:
            inc[j]-=amount-rounded(D(amount)*value/100)
            desc+=' · thu được '+str(value)+'%'
        else:raise ValueError('Giá trị ngoài phạm vi.')
    elif kind=='extend' and f['critical'] and 1<=value<=90:
        k=week_of(i,f['date'])
        end=week_of(i,str(DAY(f['date'])+timedelta(days=value)))
        if not k or f['critical']>out[k-1]:raise ValueError('Khoản chi chưa đối chiếu được với dự báo.')
        out[k-1]-=f['critical']
        if end:out[end-1]+=f['critical']
        desc=f"Giãn {money(f['critical'])} thêm {value} ngày, giả định không phí." + (' Nghĩa vụ chuyển ra ngoài kỳ.' if not end else '')
    elif kind=='owner' and 0<=value<=100000:
        inc[0]+=value*M
        desc='Vốn chủ bổ sung đầu kỳ, chưa rút lại trong 26 tuần · '+money(value*M)
    else:raise ValueError('Chưa có khoản phù hợp để mô phỏng.')
    return dict(**forecast(f['open'],inc,out,f['buffer']),description=desc)

@synchronized
def early_plan(i,amount,discount,upfront=False):
    f=analysis(i)
    inv=f['invoice']
    p=next((x for x in f['products'] if x['ok'] and x['src']=='khoan_phai_thu' and x['days']>0 and x['fastEnough'] and x['days']<=x['daysMax']),None)
    if not p or not inv or f['loss'] or not f['need'] or not 0<=amount<=inv['v'] or not 0<=discount<=300:
        raise ValueError('Chưa có hóa đơn hoặc phương án ứng hợp lệ.')
    j=week_of(i,p['draw'])
    k=week_of(i,inv['d'])
    if not j or not k or j>=k:raise ValueError('Ngày ứng chưa phù hợp.')
    rate,fee=D(str(p['rate'])),D(str(p['fee']))
    cut=rounded(D(amount)*discount/10000)
    net=amount-cut
    cash=[v+(net if n>=j else 0)-(amount if n>=k else 0) for n,v in enumerate(f['cash'],1)]
    need=max(0,f['buffer']-min(cash[j-1:k-1]))
    gross=int((D(need)/((1-fee) if upfront else 1)/M).to_integral_value(rounding='ROUND_CEILING'))*M
    cap=min(p['cap'],int((inv['v']-amount)*D(PRODUCTS[p['code']]['ty_le_ung_truoc'])))
    cost=rounded(gross*(rate*p['days']/365+fee))
    front=rounded(gross*fee) if upfront else 0
    after=[v+(gross-front if n>=j else 0)-(gross+cost-front if n>=k else 0) for n,v in enumerate(cash,1)]
    return dict(code=p['code'],amount=amount,discount=discount,upfront=upfront,cut=cut,net=net,gross=gross,
                cap=cap,cost=cost,total=cost+cut,minimum=min(after),draw=p['draw'],repay=p['repay'],days=p['days'],
                rate=p['rate'],fee=p['fee'],ok=gross<=cap and min(after)>=0,bufferOK=min(after)>=f['buffer'])

