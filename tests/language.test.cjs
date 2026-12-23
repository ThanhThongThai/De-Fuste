const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const test = require('node:test')
const assert = require('node:assert/strict')

const bundle = ['en.js','language.js'].map(file =>
  fs.readFileSync(path.resolve(__dirname, '../static', file), 'utf8')).join('\n')

function setup(saved,activeCase) {
  let click, mutated
  const attrs = {}
  const node = (data,protectedText=false) => ({
    nodeType:3, data, parentElement:{closest:()=>protectedText}, isConnected:true
  })
  const el = (...childNodes) => ({
    childNodes, nodeType:1, matches:()=>false, hasAttribute:()=>false
  })
  const label = node('Đăng nhập')
  const message = node('Tuần 4 · 200.000.000 đ',true)
  const caption = node('De Fuste · Tư vấn vốn lưu động')
  const field = { ...el(),matches:s=>s.includes('input'),value:'Giữ nguyên 02/01/2027',
    hasAttribute:k=>k==='placeholder',getAttribute:k=>attrs[k],setAttribute:(k,v)=>attrs[k]=v }
  attrs.placeholder='Nhắn theo cách của bạn…'
  const doc = {
    documentElement:{},body:el(label,message,field),
    addEventListener:(_,fn)=>click=fn,querySelectorAll:()=>[],
    querySelector:sel=>sel==='title'?el(caption):null
  }
  const context = {
    document:doc,S:{c:activeCase},localStorage:{getItem:()=>saved,setItem:(k,v)=>saved=v},
    MutationObserver:class {constructor(f){mutated=f} observe(){}}
  }
  const lang=vm.runInNewContext(bundle+'\nlanguage',context)
  const select=locale=>click({target:{closest:()=>({dataset:{language:locale}})}})
  const insert=n=>mutated([{type:'childList',addedNodes:[n]}])
  return {lang,doc,field,attrs,caption,label,message,select,node,insert,stored:()=>saved}
}

test('VI and EN preserve the focused field, original chat and amounts on a round trip',()=>{
  const {lang,doc,attrs,label,message,caption,field,select,stored}=setup()
  assert.equal(lang.code,'vi')
  select('en')
  assert.equal(stored(),'en')
  assert.equal(doc.documentElement.lang,'en')
  assert.equal(caption.data,'De Fuste · Working capital advisory')
  assert.equal(label.data,'Sign in')
  assert.equal(attrs.placeholder,'Write in your own words…')
  assert.equal(field.value,'Giữ nguyên 02/01/2027')
  assert.equal(message.data,'Tuần 4 · 200.000.000 đ')
  select('vi')
  assert.equal(caption.data,'De Fuste · Tư vấn vốn lưu động')
  assert.equal(attrs.placeholder,'Nhắn theo cách của bạn…')
  assert.equal(label.data,'Đăng nhập')
  assert.equal(stored(),'vi')
})

test('restored preference reaches titles and async updates without replacing a newer label',()=>{
  const {lang,caption,node,insert,select,doc}=setup('en')
  assert.equal(caption.data,'De Fuste · Working capital advisory')
  assert.match(lang.picker(),/data-language="en"[^>]+aria-pressed="true"/)
  const n=node('Tuần 4 · 200.000.000 đ')
  doc.body.childNodes.push(n)
  insert(n)
  insert(n)
  assert.equal(n.data,'Week 4 · 200,000,000 VND')
  n.data='Tuần 6'
  insert(n)
  select('vi')
  assert.equal(n.data,'Tuần 6')
  assert.equal(setup('fr').lang.code,'vi')
})

test('amounts, duration, rate, date and validation stay distinct in English',()=>{
  const {lang}=setup('en')
  const cases=[
    ['0 đ','VND 0'],['200.000.000 đ','200,000,000 VND'],['1,7%','1.7%'],
    ['1 tuần','1 week'],['2 tuần','2 weeks'],['1.001 tuần','1,001 weeks'],
    ['Hạn thanh toán 02/01/2027','Payment deadline 02/01/2027'],
    ['Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.','Enter a whole number from 1 to 6 for equal principal installments.'],
    ['Tôi có 3.000.000 đồng chưa chắc chắn đâu','Tôi có 3.000.000 đồng chưa chắc chắn đâu']
  ]
  for (let [vi,en] of cases) assert.equal(lang.text(vi),en)
})

test('Switching an open advisory translates the rule, checks and deadline without rewriting quoted text',()=>{
  const {doc,node,select}=setup()
  const parts=['Chưa chốt vay. Khoản thu ','tuần 21',
    ' chưa có hóa đơn, đơn hàng hoặc vụ mùa đủ căn cứ để làm nguồn trả nợ.']
  const advice=parts.map(s=>node(s))
  const check=node('Nhu cầu nếu thu muộn 2 tuần')
  const source=node('Lãi và phí cho đúng số tiền và kỳ hạn của P-MB-WC')
  const original=node('Chưa chốt vay. Khoản thu tuần 21',true)
  const question=node('Nhà cung cấp có cho phép lùi khoản chi 5.779.504.000 đ ngày 25/12/2026 mà không thu phí không? Nếu có, được lùi bao nhiêu ngày?')
  doc.body.childNodes.push(...advice,check,source,original,question)
  select('en')
  assert.equal(advice.map(n=>n.data).join(''),'Hold off on borrowing. The receipt in week 21 lacks sufficient evidence from invoices, orders or harvest proceeds to use as a repayment source.')
  assert.equal(check.data,'Funding need if collection is delayed by 2 weeks')
  assert.match(source.data,/Interest and fees .* P-MB-WC$/)
  assert.match(question.data,/5,779,504,000 VND due on 25\/12\/2026 at no cost/)
  assert.equal(original.data,'Chưa chốt vay. Khoản thu tuần 21')
  select('vi')
  assert.deepEqual(advice.map(n=>n.data),parts)
  assert.equal(check.data,'Nhu cầu nếu thu muộn 2 tuần')
})

test('TC-18 translates the unlinked case label and RM brief but preserves names and original messages',()=>{
  const name='Khách mới'
  const {doc,node,select,insert,lang}=setup('en',{unlinked:true,name})
  const question='Anh/chị đang kinh doanh gì? Một ngày thường bán được bao nhiêu đơn và giá mỗi đơn khoảng bao nhiêu?'
  const copy=[name,'Đang trao đổi · Khách mới','Cần phân biệt khoản phải chi với số muốn vay',
    'RM cần xác định phần tiền phải thực trả vào ngày đến hạn. Cùng một khoản chi, nhu cầu ứng trước sẽ khác nếu khách đã có tiền hoặc sắp thu được tiền trước hạn.',
    'Nếu tiền về kịp, cần tính lại phần còn thiếu sau khi trừ khoản thu có thể sử dụng. Nếu tiền về muộn, hãy làm rõ khách có thể thương lượng hạn chi hay phải tìm nguồn bù cho thời gian chờ.',
    'Cần thêm thông tin để xác định nhu cầu và khả năng hoàn trả.',question]
  const labels=copy.map(s=>node(s)), original=node(question,true)
  doc.body.childNodes.push(...labels,original)
  labels.forEach(insert)
  insert(original)
  const english=labels.map(n=>n.data)
  assert.equal(english[0],'New customer')
  assert.equal(english[1],'In discussion · New customer')
  assert.match(english[3],/deadline/)
  assert.match(english[4],/supplier/)
  assert.match(english[6],/average order value/)
  assert.doesNotMatch(english.join(' '),/[À-ỹ]/u)
  assert.equal(original.data,question)
  select('vi')
  assert.deepEqual(labels.map(n=>n.data),copy)
  select('en')
  assert.deepEqual(labels.map(n=>n.data),english)
  assert.equal(lang.text(name),'New customer')
  assert.equal(setup('en',{name}).lang.text(name),name)
})

test('English intake renders partial records before the first payment is confirmed',()=>{
  const {lang,select}=setup('en')
  assert.equal(lang.text('Chưa rõ hoạt động · Chưa rõ mục đích'),'Business activity unknown · Purpose unknown')
  assert.equal(lang.text('Bán đồ ăn'),'food sales')
  assert.equal(lang.text('Ban do an'),'food sales')
  assert.equal(lang.text('Chưa tính được phần thiếu của đợt chi.'),'More information is needed to calculate the payment gap.')
  assert.equal(lang.text('Thiếu 40.000.000 đ cho đợt chi.'),'Provisional payment gap of 40,000,000 VND.')
  select('vi')
  assert.equal(lang.text('Chưa rõ hoạt động · Chưa rõ mục đích'),'Chưa rõ hoạt động · Chưa rõ mục đích')
})

test('TC-18 localizes sales, cost breakdowns and late collections without changing figures',()=>{
  const {lang,select,node,insert,doc}=setup('en')
  assert.equal(lang.text('100 đơn × 40.000 đ × 26 ngày'),'100 orders × 40,000 VND × 26 days')
  assert.equal(lang.text('Lệch giữa hai cách khai · 14.000.000 đ'),'Difference between sales figures · 14,000,000 VND')
  assert.equal(lang.text('Còn lại sau chi đã khai'),'Balance after reported expenses')
  assert.equal(lang.text('90.000.000 đ trừ tiền hàng mỗi tháng 46.000.000 đ, mặt bằng 8.000.000 đ, nhân viên 12.000.000 đ, chi khác mỗi tháng 4.000.000 đ, gia đình mỗi tháng 10.000.000 đ, trả nợ mỗi tháng 0 đ. Chưa tính khoản còn thiếu.'),
    '90,000,000 VND minus monthly cost of goods 46,000,000 VND, rent 8,000,000 VND, payroll 12,000,000 VND, other monthly costs 4,000,000 VND, monthly household costs 10,000,000 VND, monthly debt payments 0 VND. Unreported expenses are excluded.')
  assert.equal(lang.text('Khoản thu dự kiến về sau hạn chi 7 ngày. Cần kiểm tra cách xoay tiền trong thời gian chờ.'),
    'The expected receipt is late by 7 days. Check how the business will cover the gap until then.')
  assert.equal(lang.text('Khoản thu dự kiến về sau hạn chi 1 ngày.'),'The expected receipt is late by 1 day.')
  assert.equal(lang.text('Đối chiếu doanh thu tiền mặt 30.000.000 đ với phần thu qua ngân hàng cùng tháng.'),
    'Compare cash sales of 30,000,000 VND with bank receipts for the same month.')
  const day=node(' ngày ')
  day.nextSibling={textContent:'17/12/2026'}
  const duration=node('7 ngày')
  const suffix=node('. Cần kiểm tra cách xoay tiền trong thời gian chờ.')
  doc.body.childNodes.push(day,duration,suffix)
  insert(day);insert(duration);insert(suffix)
  assert.equal(suffix.data,'. Check how the business will cover the gap until then.')
  assert.equal(day.data,' on ')
  assert.equal(duration.data,'7 days')
  select('vi')
  assert.equal(day.data,' ngày ')
  assert.equal(duration.data,'7 ngày')
  assert.equal(suffix.data,'. Cần kiểm tra cách xoay tiền trong thời gian chờ.')
})

test('TC-18 localizes changing checklists and the corrected gap without losing the deadline',()=>{
  const {lang,doc,node,insert,select}=setup('en')
  const pending=node('Cần làm rõ thêm về hoạt động kinh doanh, khoản cần chi, hạn thanh toán, tiền có thể dùng, nghĩa vụ trả nợ mỗi tháng, số tiền dự kiến thu, ngày tiền về, căn cứ khoản thu.')
  doc.body.childNodes.push(pending)
  insert(pending)
  assert.match(pending.data,/Payment deadline · Usable cash/)
  pending.data='Cần làm rõ thêm về nghĩa vụ trả nợ mỗi tháng, hoạt động kinh doanh.'
  insert(pending)
  assert.equal(pending.data,'Clarify · Monthly debt payments · Business activity')
  const missing=lang.text('Còn thiếu · Hoạt động · Mục đích sử dụng vốn · Ngày cần tiền · Tiền sẵn có · Số tiền muốn vay · Khoản thu dự kiến · Ngày dự kiến thu · Căn cứ khoản thu · Nợ phải trả hằng tháng')
  assert.match(missing,/Use of funds .*Monthly debt payments$/)
  assert.equal(lang.text('Với mốc tuần sau, anh/chị phải thanh toán vào ngày nào trên lịch?'),'You mentioned “next week”. What is the exact payment date?')
  assert.match(lang.text('Với mốc trong 2 tuần, anh/chị dự kiến nhận tiền vào ngày nào trên lịch?'),/within 2 weeks.*receive/)
  const render=parts=>parts.map(s=>lang.text(s)).join('')
  assert.equal(render(['Khoản chi ','60.000.000 đ',' còn thiếu ','35.000.000 đ',' sau khi trừ tiền sẵn có.']),
    'Payment 60,000,000 VND leaves a gap of 35,000,000 VND after deducting available cash.')
  assert.equal(render(['Khoản phải trả ','60.000.000 đ',' vào ','10/12/2026','. Còn thiếu ','40.000.000 đ',' sau khi trừ ','20.000.000 đ',' sẵn có.']),
    'Amount due 60,000,000 VND on 10/12/2026. Remaining gap 40,000,000 VND after deducting 20,000,000 VND available.')
  assert.equal(lang.text('Max(0, 60.000.000 đ − 20.000.000 đ). Chưa tính đệm và các khoản khác.'),
    'Max(0, 60,000,000 VND − 20,000,000 VND). Excludes the buffer and other payments.')
  select('vi')
  assert.equal(pending.data,'Cần làm rõ thêm về nghĩa vụ trả nợ mỗi tháng, hoạt động kinh doanh.')
})

test('TC-18 localizes questions chosen by the RM while chat originals remain protected',()=>{
  const {lang}=setup('en')
  const interview=fs.readFileSync(path.resolve(__dirname,'../static/interview.js'),'utf8')
  const question=vm.runInNewContext(interview+'\nivQuestion',{esc:s=>s,emphasis:s=>s})
  const text='Bên mình thường thu tiền ngay hay để khách trả sau ạ?'
  assert.equal(lang.text(question(text,true)),'Do customers usually pay immediately or pay later?')
  assert.equal(question(text,false),`<span class="original" translate="no">${text}</span>`)
  assert.equal(lang.text('Có thể đối chiếu thêm với đơn hàng, sổ bán hàng hoặc sao kê đã che định danh.'),
    'Cross-check orders, sales ledgers or redacted bank statements.')
  assert.equal(lang.text('Khách muốn dùng vốn cho tiền hàng. Mức khách đề nghị chỉ là điểm xuất phát.'),
    'The customer plans to pay for goods. The requested amount is a starting point.')
})

test('English intake fields can switch back without mutating the server response',()=>{
  const {lang,select}=setup('en')
  const data={facts:{
    cash:{label:'Usable funds',display:'70,000,000 VND'},
    dueRelative:{label:'Payment deadline',display:'in 2 weeks'}
  },prompt:'Keep 2 weeks as a relative deadline.'}
  const view=lang.intakeView(data)
  assert.equal(view.prompt,data.prompt)
  assert.equal(lang.text(view.facts.cash.display),'70,000,000 VND')
  assert.equal(lang.text(view.facts.dueRelative.display),'in 2 weeks')
  assert.equal(lang.text('trong 2 tuần'),'within 2 weeks')
  assert.equal(lang.text('sau 1 tuần'),'after 1 week')
  assert.equal(lang.text('trong tuần'),'this week')
  assert.equal(lang.text('ngày mai'),'tomorrow')
  select('vi')
  assert.equal(lang.text(view.facts.dueRelative.display),'2 tuần nữa')
  assert.equal(lang.text(view.facts.cash.display),'70.000.000 đ')
  assert.equal(data.facts.cash.display,'70,000,000 VND')
  assert.equal(data.facts.dueRelative.display,'in 2 weeks')
})
