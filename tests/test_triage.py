"""Regression tests with disposable identities and synthetic statement files."""
import io
import json
from pathlib import Path
import pytest
from openpyxl import Workbook
import app
from finance import engine
from database import store
from agents import agent
from intake import reports, interview, statements
from intake import statement_reader as reader
from test_review import sandbox, act
from test_exchange import pair
from test_interview import perform, answer, FIRST, NEXT
from test_intake_routes import newcomer

sample=(Path(__file__).resolve().parents[1]/'static'/'sao-ke-mau.csv').read_bytes()

def preview(c,raw=sample,kind='csv',consent='1'):
    s=c.get('/api/current').json()
    return c.post('/api/interview/statement',content=raw,headers={
        'x-case-id':s['id'],'x-case-rev':str(s['rev']),'x-statement-type':kind,'x-preview-consent':consent})

def share(c,data):
    return perform(c,'statement',receipt=data['receipt'],checked=True)

def test_csv_and_xlsx():
    m=reader.parse(sample,'csv')
    assert (m['credit'],m['debit'],m['net'],m['closing'])==(54000000,32000000,22000000,48000000)
    assert m['reconciled'] and m['months']['2026-11']['credit']==36000000
    x=Workbook()
    x.active.append(['Date','Amount','Balance','Description'])
    x.active.append(['2026-12-02',-12000000,48000000,'PRIVATE-1'])
    x.active.append(['2026-11-28',10000000,60000000,'PRIVATE-2'])
    buf=io.BytesIO()
    x.save(buf)
    res=statements.read(buf.getvalue(),'xlsx')
    assert res['count']==2 and res['closing']==48000000 and 'PRIVATE' not in str(res)
    x.active['C3']='=10+1'
    buf=io.BytesIO()
    x.save(buf)
    with pytest.raises(reader.Issue):reader.parse(buf.getvalue(),'xlsx')

@pytest.mark.parametrize('raw',[
    'Date;Amount;Balance\n01/01/2026;5000;9000\n02/01/2026;-1000;7000',
    'Date;Credit;Debit\n01/01/2026;100;100',
    'Date;Amount;Currency\n01/02/2026;10;USD',
    'Date;Amount\n01/02/2026;10\n01/02/2026;10',
    'Date;Amount\n31/02/2026;10',
    'Date;Amount\n10/10/2026;1.25',
    'Date;Amount\n10/10/2026;=1+1',
    'Date;Debit\n10/10/2026;1000',
    'Date;Amount;Amount\n10/10/2026;1;2'])
def test_bad_csv(raw):
    with pytest.raises(reader.Issue):reader.parse(raw.encode(),'csv')

def fake_pdf(content):
    buf=io.BytesIO()
    buf.write(b'%PDF-1.4\n')
    objects=[b'<< /Type /Catalog /Pages 2 0 R >>',b'<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 600 800] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Courier >>',
        b'<< /Length %d >>\nstream\n'%len(content)+content+b'\nendstream']
    pointers=[]
    for n,part in enumerate(objects,1):
        pointers.append(buf.tell())
        buf.write(b'%d 0 obj\n'%n+part+b'\nendobj\n')
    pos=buf.tell()
    buf.write(b'xref\n0 6\n0000000000 65535 f \n')
    for n in pointers:buf.write(b'%010d 00000 n \n'%n)
    buf.write(b'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n'%pos)
    return buf.getvalue()

def test_pdf_text_or_scan():
    pdf=fake_pdf(b'BT /F1 10 Tf 40 650 Td (Date          Amount      Balance) Tj 0 -15 Td (2026-11-30    12000       18000) Tj 0 -15 Td (2026-12-01    -8000       10000) Tj ET')
    assert statements.read(pdf,'pdf')['closing']==10000
    with pytest.raises(reader.Issue):reader.parse(fake_pdf(b''),'pdf')

def test_statement_not_shared_until_confirmed(sandbox,monkeypatch):
    monkeypatch.setattr(agent,'plan',lambda *a,**k:pytest.fail('no GPT for statements'))
    r,s=pair(sandbox,'SME1339')
    assert preview(s).status_code==409
    perform(s,'start',checked=True)
    answer(s,FIRST)
    answer(s,NEXT)
    before=r.get('/api/current').json()
    assert preview(r).status_code==403
    assert preview(s,consent='0').status_code==422
    assert preview(s,b'x'*(reader.LIMIT+1)).status_code==413
    data=preview(s).json()
    assert r.get('/api/current').json()==before
    assert 'statement' not in before['intake']
    assert perform(s,'statement',receipt=data['receipt']).status_code==422
    assert share(s,dict(receipt='00'+data['receipt'])).status_code==409
    assert share(sandbox('sme1339'),data).status_code==409
    res=share(s,data).json()['intake']
    assert 'tài khoản khác' in res['prompt'] and 'rationale' not in res
    assert '52.000.000' in res['facts']['cash']['display']
    assert share(s,data).status_code==409
    answer(s,'Tôi còn tiền mặt')
    live=r.get('/api/current').json()['intake']
    assert live['statement']==data['summary']
    assert any('4.000.000' in row['impact'] for row in live['rationale']['rows'])
    assert any('12.000.000' in row['proof'] and '12/2026' in row['proof'] for row in live['rationale']['rows'])
    assert perform(s,'submit',checked=True).is_success
    q=act(r,'interview/report',version=1).json()
    assert q['statement']==data['summary'] and q['rationale']==live['rationale']
    assert not any('48000000' in str(x) for x in r.get('/api/history').json())
    assert not preview(s).is_success
    old=store.get('SME1339')['intake']
    old['statement']['closing']=1
    assert not reports.verify('SME1339',old)
    assert perform(s,'resume',checked=True).is_success
    assert share(s,preview(s,b'Date,Amount\n01/11/2026,1300000').json()).is_success
    assert perform(s,'submit',checked=True).is_success
    assert act(r,'interview/report',version=1).json()['statement']==q['statement']
    assert act(r,'interview/report',version=2).json()['statement']['credit']==1300000

def test_new_statement_private(sandbox,monkeypatch):
    r,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    data=preview(s,b'Date,Amount,Detail\n01/10/2026,7986524,SECRET-DESCRIPTION').json()
    assert 'SECRET' not in str(data)
    assert share(s,data).is_success
    payload=[]
    def stub(req,*a,**kw):
        payload.append(req)
        return dict(mode='FORMAT')
    monkeypatch.setattr(agent,'plan',stub)
    assert perform(s,'answer',text='Bán tạp hóa, đơn hàng lớn, cần nhập hàng.',live=True).is_success
    assert 'SECRET' not in str(payload) and '7986524' not in str(payload) and 'statement' not in str(payload)
    assert 'SECRET' not in json.dumps(store.get(store.NEW_INTAKE))
    assert perform(s,'stop').is_success
    assert 'statement' not in r.get('/api/current').json()['intake']

def test_scope_and_receipt_expiration(sandbox,monkeypatch):
    from types import SimpleNamespace
    r,s=pair(sandbox,'SME1339')
    perform(s,'start',checked=True)
    data=preview(s).json()
    monkeypatch.setattr(statements,'time',SimpleNamespace(time=lambda:10**11))
    assert share(s,data).status_code==409
    assert 'statement' not in store.get('SME1339')['intake']

def test_quick_route_and_followup(sandbox):
    r,s=pair(sandbox,'SME1091')
    assert 'quickDefaults' not in s.get('/api/current').json()['intake']
    start=perform(s,'start',checked=True).json()['intake']
    assert 'quickDefaults' not in r.get('/api/current').json()['intake']
    fields={**start['quickDefaults'],'purpose':'Tiền hàng'}
    bad={**fields,'cash':-1}
    assert perform(s,'quick',quick=bad,checked=True).status_code==422
    assert perform(r,'quick',quick=fields,checked=True).status_code==403
    assert perform(s,'quick',quick=fields).status_code==422
    assert perform(s,'quick',quick=fields,checked=True).json()['intake']['status']=='active'
    assert perform(s,'quick',quick=fields,checked=True).status_code==409
    assert perform(s,'submit',checked=True).is_success
    assert act(r,'interview/report',version=1).json()['fields']['due']['turn']==1

def test_thin_not_eligible_and_math(sandbox):
    r,s=pair(sandbox,'SME1339')
    start=perform(s,'start',checked=True).json()['intake']
    assert 'quickDefaults' not in start
    fields=dict(cash=1,due='2026-12-07',bill=1,purpose='Tiền hàng')
    assert perform(s,'quick',quick=fields,checked=True).status_code==409
    answer(s,FIRST)
    answer(s,NEXT)
    answer(s,'Bên bán đồng ý cho lùi 30 ngày.')
    rm=r.get('/api/current').json()['intake']['rationale']
    assert rm['next']['key']=='difference'
    assert '5.000.000' in rm['lead'] and '7 ngày' in str(rm['rows'])
    assert perform(r,'follow',topic='difference').is_success
    a=answer(s,'Để dự phòng phát sinh.')
    assert 'differenceReason' in a['facts']
    assert r.get('/api/current').json()['intake']['rationale']['next']['key']!='difference'

def test_unusual_order_and_deposit(sandbox):
    r,s=newcomer(sandbox)
    perform(s,'start',checked=True)
    x=answer(s,'Tôi bán tạp hóa, có đơn hàng lớn, cần vay 70 triệu để nhập hàng.')
    assert 'đặt cọc' in x['prompt']
    y=answer(s,'Chưa nhận cọc, tôi phải ứng toàn bộ.')
    assert 'Chưa nhận cọc' in y['facts']['depositState']['display']
    assert 'đặt cọc' not in y['prompt']

def test_complete_form_and_cash_not_increased_by_deposit(sandbox):
    r,s=pair(sandbox,'SME0007')
    x=perform(s,'start',checked=True).json()['intake']
    cash=x['quickDefaults']['cash']
    invoice=engine.AR['SME0007'][0]
    fields=dict(purpose='Tiền hàng',bill=cash+10000000,cash=cash,need=10000000,
        due='2027-03-01',debt=0,source='Hóa đơn',incoming=invoice['v'],payday=invoice['d'])
    x=perform(s,'quick',quick=fields,checked=True).json()['intake']
    assert x['status']=='ready' and not x['missing']
    assert not store.get('SME0007').get('run')
    assert perform(s,'edit').is_success
    x=answer(s,'Đơn hàng lớn, tôi đã nhận cọc 20 triệu.')
    assert x['facts']['deposit']['display']=='20.000.000 đ'
    assert store.get('SME0007')['intake']['facts']['cash']==cash
    assert 'Đơn hàng khác thường' in str(r.get('/api/current').json()['intake']['rationale'])

def test_declined_extension_is_not_recorded_as_agreed():
    from intake import intake_review as explain
    assert 'delayDays' not in explain.classify('nha cung cap chua dong y cho lui 30 ngay','timing')
    assert 'delayDays' not in explain.classify('ben ban co the cho lui 30 ngay','timing')
    assert explain.classify('ben ban cho lui 30 ngay','timing')['delayDays']==30
