"""Read a single VND statement in an isolated process. Only aggregates leave this module."""
import csv
import io
import json
import logging
import re
import sys
import unicodedata
from datetime import date, datetime
from zipfile import ZipFile

LIMIT = 2 * 1024 * 1024
MAX_ROWS = 2500
HEADER = {
    'date': {'ngay', 'ngay giao dich', 'ngay hach toan', 'ngay gd', 'date', 'transaction date', 'posting date'},
    'in': {'ghi co', 'phat sinh co', 'tien vao', 'thu', 'co', 'credit', 'credit amount', 'so tien ghi co'},
    'out': {'ghi no', 'phat sinh no', 'tien ra', 'chi', 'no', 'debit', 'debit amount', 'so tien ghi no'},
    'balance': {'so du', 'so du sau gd', 'so du sau giao dich', 'balance', 'running balance', 'so du cuoi'},
    'signed': {'so tien', 'amount', 'so tien giao dich', 'transaction amount'},
    'currency': {'loai tien', 'currency', 'tien te'},
}

class Issue(Exception):
    pass

def norm(s):
    s=unicodedata.normalize('NFKD',str(s or '').lower().replace('đ','d'))
    return ' '.join(re.findall(r'[a-z0-9]+',''.join(c for c in s if not unicodedata.combining(c))))

def label(s):
    w=norm(s)
    if re.search(r'\b(usd|eur|jpy|gbp|cny|thb|aud|sgd|krw)\b',w):
        return 'foreign'
    w=re.sub(' (vnd|d)$','',w)
    return next((k for k,choices in HEADER.items() if w in choices),None)

def header(row):
    cols=[label(x) for x in row]
    if 'date' not in cols:return None
    if 'foreign' in cols:raise Issue('Chỉ hỗ trợ sao kê một tài khoản bằng VND.')
    if not ('signed' in cols or {'in','out'}<=set(cols)):return None
    if any(cols.count(k)>1 for k in HEADER) or ('signed' in cols and ('in' in cols or 'out' in cols)):
        raise Issue('Có nhiều cột tiền hoặc ngày trùng nghĩa. Hãy giữ một bộ cột duy nhất.')
    return {k:cols.index(k) for k in HEADER if k in cols}

def amount(value,empty=False):
    if value is None or str(value).strip() in ('','-','–'):
        if empty:return 0
        raise Issue('thiếu số tiền hoặc số dư.')
    if type(value) in (int,float):
        if abs(value)>10**14 or int(value)!=value:raise Issue('số tiền VND không hợp lệ.')
        return int(value)
    s=re.sub(r'\s*(?:vnd|đ|₫)$','',str(value).strip(),flags=re.I)
    if re.fullmatch(r'\([0-9,. ]+\)',s):s='-'+s[1:-1]
    s=re.sub(r'[.,]00$','',s)
    if not re.fullmatch(r'[+-]?(?:\d{1,15}|\d{1,3}([., ])\d{3}(?:\1\d{3})*)',s):
        raise Issue('số tiền không rõ đơn vị. Dùng đồng nguyên, ví dụ 1.250.000.')
    result=int(re.sub('[., ]','',s))
    if abs(result)>10**14:raise Issue('số tiền vượt phạm vi hỗ trợ.')
    return result

def parse_day(s):
    if isinstance(s,datetime):return s.date()
    if isinstance(s,date):return s
    s=re.sub(r'[ T]\d\d?:\d\d(?::\d\d)?$','',str(s).strip())
    for fmt in ('%d/%m/%Y','%Y-%m-%d','%d-%m-%Y','%d.%m.%Y'):
        try:return datetime.strptime(s,fmt).date()
        except ValueError:pass
    raise Issue('ngày không hợp lệ. Hãy dùng ngày/tháng/năm.')

def sheet(raw):
    with ZipFile(io.BytesIO(raw)) as z:
        entries=z.infolist()
        if len(entries)>180 or sum(a.file_size for a in entries)>12*1024**2 or any(a.flag_bits&1 or a.filename.lower().endswith(('.bin','.exe')) for a in entries):
            raise Issue('Tệp Excel quá lớn, có macro hoặc đã khóa. Hãy xuất lại CSV.')
    from openpyxl import load_workbook
    book=load_workbook(io.BytesIO(raw),read_only=True,data_only=False,keep_links=False)
    try:
        if len(book.worksheets)!=1:raise Issue('Hãy gửi một trang tính duy nhất cho một tài khoản.')
        page=book.worksheets[0]
        if (page.max_column or 0)>40 or (page.max_row or 0)>MAX_ROWS+30:raise Issue('Bảng quá lớn. Hãy chia nhỏ kỳ sao kê.')
        page.reset_dimensions()
        for row in page.iter_rows(max_col=41):
            if row[-1].value is not None:raise Issue('Chỉ nhận bảng tối đa 40 cột.')
            if any(c.data_type in ('f','e') for c in row):raise Issue('Tệp có công thức hoặc ô lỗi. Hãy xuất bảng giá trị hoặc CSV.')
            yield [c.value for c in row[:-1]]
    finally:book.close()

def pdf_rows(raw):
    from pypdf import PdfReader
    pdf=PdfReader(io.BytesIO(raw))
    if pdf.is_encrypted:raise Issue('PDF đang có mật khẩu. Hãy dùng bản xuất CSV hoặc Excel.')
    if len(pdf.pages)>20:raise Issue('Chỉ hỗ trợ PDF tối đa 20 trang.')
    for page in pdf.pages:
        lines=page.extract_text(extraction_mode='layout').splitlines()
        if not any(s.strip() for s in lines):
            raise Issue('Trang PDF không đọc được chữ. Bản quét hoặc ảnh cần xuất lại CSV/Excel.')
        # Require a stable table on each page. Never guess where a missing cell belongs.
        parsed=False
        for line in lines:
            if not line.strip():continue
            cells=re.split(r'\s*[;|\t]\s*',line.strip()) if re.search('[;|\t]',line) else re.split(r'\s{2,}',line.strip())
            if not parsed:
                if not header(cells):
                    if re.match(r'^\s*\d{1,4}[-/.]\d{1,2}[-/.]\d',line):raise Issue('PDF có giao dịch ngoài bảng. Hãy xuất CSV/Excel.')
                    continue
                parsed=True
                width=len(cells)
            if re.fullmatch(r'(?:trang|page) \d+(?: \d+| of \d+)?',norm(line)):continue
            if len(cells)!=width:raise Issue('Các cột PDF không thẳng hàng. Hãy dùng CSV/Excel để tránh đọc sai.')
            yield cells
        if not parsed:raise Issue('PDF thiếu tiêu đề cột hoặc là bản quét. Hãy xuất CSV/Excel.')

def rows(raw,kind):
    if kind=='xlsx':
        if not raw.startswith(b'PK'):raise Issue('Sai định dạng Excel.')
        yield from sheet(raw)
    elif kind=='pdf':
        if not raw.startswith(b'%PDF-'):raise Issue('Sai định dạng PDF.')
        yield from pdf_rows(raw)
    else:
        text=raw.decode('utf-16' if raw.startswith((b'\xff\xfe',b'\xfe\xff')) else 'utf-8-sig')
        if '\x00' in text:raise Issue('Hãy xuất CSV UTF-8.')
        for sep in (';',',','\t','|'):
            reader=csv.reader(io.StringIO(text),delimiter=sep,strict=True)
            for n,row in enumerate(reader):
                if n>=25:break
                if header(row):
                    yield row
                    yield from reader
                    return
        raise Issue('Không nhận diện cột CSV. Xem mẫu ngày, ghi nợ và ghi có.')

def parse(raw,kind):
    if not raw or len(raw)>LIMIT or kind not in ('csv','xlsx','pdf'):raise Issue('Chọn CSV, XLSX hoặc PDF có chữ, tối đa 2 MB.')
    cols=None
    data=[]
    seen=set()
    for n,row in enumerate(rows(raw,kind),1):
        if n>MAX_ROWS+30 or len(row)>40:raise Issue('Tối đa 2.500 giao dịch và 40 cột.')
        if not any(x is not None and str(x).strip() for x in row):continue
        if not cols:
            cols=header(row)
            continue
        if kind=='pdf' and header(row)==cols:continue
        try:
            if len(row)<=max(cols.values()):raise Issue('thiếu cột.')
            get=lambda key:row[cols[key]]
            if 'currency' in cols and norm(get('currency'))!='vnd':raise Issue('chỉ nhận giao dịch VND.')
            day=parse_day(get('date'))
            if 'signed' in cols:
                delta=amount(get('signed'))
            else:
                inc=amount(get('in'),True)
                out=amount(get('out'),True)
                if min(inc,out)<0 or (inc>0)==(out>0):raise Issue('cần một số dương ở đúng một cột ghi nợ hoặc ghi có.')
                delta=inc-out
            if not delta:raise Issue('giá trị giao dịch bằng 0.')
            bal=amount(get('balance')) if 'balance' in cols else None
            ident=tuple(str(v or '').strip() for v in row)
            if ident in seen:raise Issue('trùng nguyên dòng giao dịch. Hãy bổ sung mã giao dịch hoặc kiểm tra tệp.')
            seen.add(ident)
            data.append((day,delta,bal))
        except Issue as exc:raise Issue(f'Dòng dữ liệu {len(data)+1} · {exc}') from None
    if not data:raise Issue('Chưa đọc được giao dịch hợp lệ. Hãy kiểm tra tiêu đề và kỳ sao kê.')
    if len(data)>MAX_ROWS:raise Issue('Tối đa 2.500 giao dịch.')
    def valid(seq):
        return all(a[0]<=b[0] and (a[2] is None or a[2]+b[1]==b[2]) for a,b in zip(seq,seq[1:]))
    if not valid(data):
        data.reverse()
        if not valid(data):raise Issue('Thứ tự ngày hoặc số dư sau giao dịch không khớp. Kiểm tra thứ tự, giao dịch thiếu và tài khoản.')
    groups={}
    for day,v,_ in data:
        rec=groups.setdefault(day.strftime('%Y-%m'),dict(credit=0,debit=0))
        rec['credit' if v>0 else 'debit']+=abs(v)
    if len(groups)>24:raise Issue('Hãy chọn tối đa 24 tháng có giao dịch.')
    credit=sum(max(v,0) for _,v,_ in data)
    debit=sum(max(-v,0) for _,v,_ in data)
    if max(credit,debit)>9007199254740991:raise Issue('Tổng vượt phạm vi hiển thị chính xác. Hãy chia nhỏ kỳ sao kê.')
    return dict(format=kind,count=len(data),start=data[0][0].isoformat(),end=data[-1][0].isoformat(),
                credit=credit,debit=debit,net=credit-debit,closing=data[-1][2],months=groups,
                reconciled='balance' in cols and len(data)>1)

if __name__=='__main__':
    logging.disable(logging.CRITICAL)
    try:result={'summary':parse(sys.stdin.buffer.read(LIMIT+1),sys.argv[1])}
    except Issue as exc:result={'error':str(exc)}
    except Exception:result={'error':'Không thể đọc an toàn. Hãy dùng tệp mẫu hoặc xuất lại bảng CSV UTF-8, XLSX không mật khẩu.'}
    sys.stdout.buffer.write(json.dumps(result).encode('ascii'))
