const test = require('node:test')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')

const source = file => fs.readFileSync(path.join(__dirname,'../static',file+'.js'),'utf8')
const scripts = ['en','language','components','screens','views','insights','signals'].map(source)
const main = source('app').split('setInterval(checkState,')[0] // Stop before polling and login.

function setup(rows, locale='en') {
  const requests=[], field={value:'',focus(){this.focused=true}}
  const ctx = {
    rows, requests, icons:{}, notices:[], detail:null,
    localStorage:{getItem:()=>locale},
    MutationObserver:class {observe(){}},
    document:{
      documentElement:{}, addEventListener(){},
      querySelector:sel=>sel==='#question'?field:sel==='title'?{}:null
    }
  }
  const ui=vm.runInNewContext([...scripts,main,`
    S.role='rm'; S.c={id:'OTHER'}; cases=rows
    go=async page=>{S.page=page}
    api=async (path,body)=>{requests.push({path,id:body.id});return detail}
    toast=msg=>notices.push(msg)
    ;({S,alertStrip,radarChanges,radarOverview,radarStage,signalCases,caseStatus,hero,filtered,tableContents,signalChange,signalEvent,
       text:language.text,act:(a,rev=2)=>act({dataset:{a,rev:String(rev)}})})
  `].join('\n'),ctx)
  return {...ui,ctx,field,requests}
}

function row(id='SME1091',changes={}){
  return {id,rev:2,name:'Công ty & <Sample>',cat:'pending',consent:true,
    pendingAnalysis:true,alert:true,waiting:true,need:null,
    signal:{kind:'expense',entryKind:'expense',first:3,negative:8,cat:'soon',
      previousNeed:4035000000,need:4335000000,delta:300000000,
      deficit:3457704000,buffer:877044000,asof:'2026-12-03',
      amount:300000000,week:4,...changes}}
}

test('RM radar separates eligible previews from saved totals and preserves queue and filters',()=>{
  const urgent={...row('SME0009',{kind:'baseline',first:1,cat:'urgent',delta:null,previousNeed:null}),alert:false,waiting:false}
  const early={...urgent,id:'SME0007',signal:{...urgent.signal,first:2}}
  const rows=[early,urgent,{...row('SME1339'),cat:'intake',alert:false,signal:null},
    {...row('SME0024',{kind:'baseline',need:0}),alert:false,waiting:false}]
  const ui=setup(rows)
  const before=JSON.stringify(rows)
  assert.match(ui.radarOverview(),/Đã sàng lọc · 3 \/ 4/)
  assert.match(ui.radarChanges(),/signalAsk:SME0009/)
  assert.match(ui.hero(),/Chưa có bản phân tích còn hiệu lực/)
  assert.doesNotMatch(ui.hero(),/4\.335/)
  assert.equal(JSON.stringify(rows),before)
  ui.S.page='queue'
  assert.equal(ui.radarChanges(),'')
  rows.push(row())
  assert.match(ui.radarChanges(),/signalReview:SME1091/)
  ui.S.page='home'
  assert.match(ui.radarChanges(),/signalAsk:SME1091/)
  ui.S.cat='pending'; ui.S.q='1091'
  assert.deepEqual(Array.from(ui.filtered(),x=>x.id),['SME1091'])
  ui.S.role='sme'
  assert.equal(ui.radarChanges(),'')
  assert.equal(ui.alertStrip(row()),'')
})

test('unread changes win over earlier gaps, acknowledged changes still appear in review',()=>{
  const base={...row('SME0009',{first:1,kind:'baseline'}),alert:false}
  const older=row('SME0100',{first:4})
  const edited=row('SME1091',{first:3,kind:'source'})
  const ui=setup([base,older,edited])
  const html=ui.radarChanges()
  assert.match(html,/Hồ sơ có thay đổi · 2/)
  assert.match(html,/signalReview:SME1091/)
  assert.equal(html.match(/Dữ liệu tham chiếu đã thay đổi/g)?.length,1)
  edited.alert=false
  assert.match(ui.radarChanges(),/signalReview:SME0100/)
  older.alert=false
  assert.match(ui.radarChanges(),/signalReview:SME0009/)
  assert.deepEqual(Array.from(ui.signalCases().priority,c=>c.id),['SME0009','SME1091','SME0100'])
  ui.S.page='queue'
  assert.equal(ui.radarChanges(),'')
})

test('Radar partitions the portfolio and never flags a current saved result as a new warning',()=>{
  const baseline={...row('SME1091',{kind:'baseline'}),alert:false,waiting:false}
  const watch={...baseline,id:'SME0024',signal:{...baseline.signal,need:0,first:null,negative:0}}
  const saved={...baseline,id:'SME0009',cat:'soon',need:4335000000}
  const savedZero={...watch,id:'SME0010',cat:'stable',need:0}
  const held={...baseline,id:'SME1339',cat:'intake',signal:null}
  const ui=setup([savedZero,held,saved,baseline,watch])
  assert.deepEqual({...ui.signalCases().counts},{review:1,watch:1,saved:2,held:1})
  assert.match(ui.radarOverview(),/Đã sàng lọc · 4 \/ 5/)
  assert.match(ui.hero(),/2 \/ 5 hồ sơ đã phân tích/)
  assert.deepEqual(Array.from(ui.signalCases().priority,c=>c.id),['SME1091'])
  assert.equal(ui.alertStrip({...baseline,canRestore:true}),'')
  assert.match(ui.alertStrip(watch),/Theo dõi/)
  assert.equal(ui.radarStage({...baseline,consent:false}),'held')
  assert.equal(ui.radarStage({...baseline,intake:{locked:true}}),'held')
  ui.S.stage='saved'
  assert.deepEqual(Array.from(ui.filtered(),c=>c.id),['SME0010','SME0009'])
  ui.S.page='list'
  assert.equal(ui.filtered().length,5)
  assert.equal(ui.requests.length,0)
})

test('marking a changed case seen, including a zero need, does not complete its analysis',()=>{
  const c=row('SME1091',{kind:'income',need:0,negative:0,first:null})
  const ui=setup([c])
  for(const status of ['pending','unavailable','budget','ready']){
    c.signal.autoReview={status}
    assert.equal(ui.radarStage(c),'review')
  }
  delete c.signal.autoReview
  c.alert=false
  c.waiting=false
  assert.match(ui.radarChanges(),/Đã xem · Chờ phân tích/)
  assert.match(ui.caseStatus(c),/Đã xem · Chờ phân tích/)
  ui.S.stage='review'
  assert.equal(ui.filtered().length,1)
  c.cat='stable';c.need=0;c.signal.kind='baseline'
  assert.equal(ui.filtered().length,0)
  assert.equal(ui.radarChanges(),'')
  assert.equal(ui.radarStage(c),'saved')
})

test('screening filters keep changed cases separate from baseline windows and never fill saved columns',()=>{
  const clean=(id,signal)=>({...row(id,{kind:'baseline',...signal}),alert:false})
  const rows=[clean('SME0001',{first:1}),clean('SME0002',{first:4}),
    clean('SME0003',{first:null,negative:0}),row('SME0004',{first:1}),clean('SME0005',{first:null,negative:0,need:0})]
  const ui=setup(rows)
  ui.S.stage='review'
  for(const [bucket,id] of Object.entries({first:'SME0001',later:'SME0002',buffer:'SME0003',changed:'SME0004'})){
    ui.S.bucket=bucket
    assert.deepEqual(Array.from(ui.filtered(),x=>x.id),[id])
  }
  assert.match(ui.tableContents(),/Nhu cầu sơ bộ/)
  assert.match(ui.tableContents(),/signalReview:SME0004/)
  assert.match(ui.tableContents(),/4,335 tỷ/)
  ui.S.page='list'
  assert.match(ui.tableContents(),/Nhu cầu đã lưu/)
  assert.doesNotMatch(ui.tableContents(),/4,335 tỷ/)
  assert.equal(ui.filtered().length,5)
})

test('change, source, undo and buffer-only signals preserve amounts and missing evidence',()=>{
  const c=row(), ui=setup([c])
  const html=ui.radarChanges()
  assert.match(html,/4\.035\.000\.000 đ/)
  assert.match(html,/4\.335\.000\.000 đ/)
  assert.match(html,/\+300\.000\.000 đ \(\+7,43%\)/)
  assert.match(html,/Công ty &amp; &lt;Sample&gt;/)
  assert.equal(ui.text(ui.signalChange(c.signal)),'+300,000,000 VND (+7.43%)')
  assert.equal(ui.text(ui.signalEvent(c.signal)),'New outflow · 300,000,000 VND · Week 4')
  assert.equal(ui.text(ui.signalEvent({...c.signal,kind:'undo'})),'Outflow reversed · 300,000,000 VND · Week 4')
  assert.equal(ui.text(ui.signalChange({previousNeed:4335000000,delta:-300000000})),'−300,000,000 VND (−6.92%)')
  assert.equal(ui.text(ui.signalChange({previousNeed:0,delta:100000000})),'+100,000,000 VND')
  assert.equal(ui.text(ui.signalChange({previousNeed:0,delta:0})),'Unchanged')
  const first=row('SME0024',{previousNeed:0,first:null,negative:0,need:100000000,delta:100000000})
  assert.match(ui.alertStrip(first),/Số dư không âm nhưng thấp hơn đệm/)
  assert.doesNotMatch(ui.alertStrip(first),/NaN|Infinity|%|Tuần âm đầu/)
  const stale=row('SME1000',{kind:'source',previousNeed:null,delta:null})
  assert.match(ui.alertStrip(stale),/Chưa có mốc đối chiếu/)
  assert.doesNotMatch(ui.alertStrip(stale),/Thay đổi nhu cầu|Không đổi/)
  assert.match(ui.alertStrip({...c,alert:{seen:false}}),/data-a="ack"/)
  assert.doesNotMatch(ui.alertStrip({...c,alert:{seen:true}}),/data-a="ack"/)
  assert.equal(ui.alertStrip({...c,consent:false}),'')
  assert.equal(ui.alertStrip({...c,intake:{locked:true}}),'')
})

test('case alert leads with the buffered estimate and timing, retaining evidence and safety notices',()=>{
  const c=row('SME1091',{first:1,negative:26,week:1,amount:22000000000,
    previousNeed:5035000000,need:27035000000,delta:22000000000,autoReview:{status:'pending'}})
  const ui=setup([c])
  const html=ui.alertStrip(c)
  const [primary,evidence]=html.split('<details class="sgBasis">')
  assert.doesNotMatch(primary,/Công ty|Dữ liệu đã thay đổi|5\.035\.000\.000/)
  assert.match(primary,/Khoản chi mới · 22\.000\.000\.000 đ · Tuần 1/)
  assert.match(primary,/Nhu cầu vốn gồm đệm<\/dt><dd>27\.035\.000\.000 đ/)
  assert.match(primary,/Thay đổi nhu cầu<\/dt><dd>\+22\.000\.000\.000 đ \(\+436,94%\)/)
  assert.match(primary,/Tuần âm đầu tiên<\/dt><dd>1<\/dd>/)
  assert.match(primary,/Số tuần âm<\/dt><dd>26 \/ 26/)
  assert.match(primary,/Đánh dấu đã xem/)
  const summary=evidence.split('</summary>')[0]
  assert.match(summary,/Dự báo sơ bộ 26 tuần · Ngày dữ liệu 03\/12\/2026 · Chưa phải đề xuất vay\./)
  assert.match(summary,/Bản nháp và tư vấn cũ đã hết hiệu lực\./)
  assert.match(evidence,/Trước thay đổi<\/dt><dd>5\.035\.000\.000 đ/)
  assert.match(evidence,/Thiếu trước đệm[\s\S]+Mức đệm/)
  assert.match(ui.radarChanges(),/Công ty &amp; &lt;Sample&gt;/)
  assert.equal(ui.text('Dự báo sơ bộ 26 tuần · Ngày dữ liệu 03/12/2026 · Chưa phải đề xuất vay.'),
    'Preliminary 26-week forecast · As of 03/12/2026 · No loan recommendation.')
  assert.equal(ui.text('Nhu cầu vốn gồm đệm'),'Funding need incl. buffer')
  assert.equal(ui.requests.length,0)
})

test('a closed gap keeps its decrease and does not suggest a negative week',()=>{
  const c=row('SME1091',{kind:'income',entryKind:'income',first:null,negative:0,cat:'stable',
    need:0,deficit:0,delta:-4035000000,amount:5000000000})
  const html=setup([c]).alertStrip(c)
  assert.match(html,/Nhu cầu vốn gồm đệm<\/dt><dd>0 đ/)
  assert.match(html,/−4\.035\.000\.000 đ \(−100%\)/)
  assert.match(html,/Dự báo không âm và đủ đệm/)
  assert.doesNotMatch(html,/sgIncrease|Tuần âm đầu|Số tuần âm/)
})

test('Draft AI question opens the matching RM case, focuses an editable draft and never sends',async()=>{
  for(const locale of ['vi','en']){
    const c=row(),ui=setup([c],locale)
    ui.ctx.detail=c
    await ui.act('signalAsk:SME1091')
    assert.equal(ui.S.c.id,'SME1091')
    assert.equal(ui.S.page,'chat')
    assert.equal(ui.field.focused,true)
    assert.match(ui.field.value,locale==='vi'?/Điều gì đã thay đổi/:/What changed/)
    assert.doesNotMatch(ui.field.value,/[0-9]|SME|Sample/)
    assert.deepEqual(ui.requests.map(x=>x.path),['open'])
    ui.field.value='edited'
    await ui.act('signalReview:SME1091')
    assert.equal(ui.S.page,'lab')
    assert.equal(ui.field.value,'edited')
  }
})

test('changed revision, wrong case, locked intake or missing consent cannot seed an old question',async()=>{
  for(const override of [{id:'SME0009'},{rev:3},{consent:false},{signal:null},{intake:{locked:true}}]){
    const c=row(),ui=setup([c])
    ui.ctx.detail={...c,...override}
    await ui.act('signalAsk:SME1091')
    assert.equal(ui.field.value,'')
    assert.deepEqual(ui.requests.map(x=>x.path),['open'])
  }
  const ui=setup([row()])
  ui.S.role='sme'
  await ui.act('signalAsk:SME1091')
  assert.equal(ui.requests.length,0)
})

test('the automatic review distinguishes a trial from today’s estimate in both languages',()=>{
  const review={status:'ready',timing:'pre_existing',effect:'lower',previousFirst:3,
    trial:{tool:'shift_entry',amount:300000000,fromWeek:4,toWeek:6,need:4035000000,first:3,negative:8},
    questions:{en:'Which dates should we verify?',vi:'Cần xác minh ngày nào?'}}
  const c=row('SME1091',{autoReview:review}),ui=setup([c])
  const html=ui.radarChanges()
  assert.match(html,/before the week 4 entry/)
  assert.match(html,/week 4 to week 6 at no cost/)
  assert.match(html,/4,035,000,000 VND/)
  assert.match(html,/4\.335\.000\.000/)
  assert.match(html,/8 tuần âm/)
  assert.match(html,/Cần xác minh ngày nào/)
  assert.match(html,/<details class="sgTrial"><summary>[\s\S]+?before the week 4 entry[\s\S]+?View scenario[\s\S]+?<\/summary>\s*<p>If /)
  assert.match(html,/<\/details>\s*<div class="sgQuestion"><b>Hỏi khách hàng/)
  assert.match(html,/role="status"/)
  assert.equal(ui.requests.length,0)
  review.questions.en='<script>alert(0)</script>'
  assert.doesNotMatch(ui.radarChanges(),/<script>/)
  ui.S.role='sme'
  assert.equal(ui.alertStrip(c),'')
  assert.equal(ui.radarChanges(),'')
})

test('pending, failed or capped checks keep the local figures without an invented review',()=>{
  for(const status of ['pending','budget','unavailable']){
    const ui=setup([row('SME1091',{autoReview:{status}})])
    const html=ui.radarChanges()
    assert.match(html,/4\.335\.000\.000/)
    assert.match(html,/sgStatus/)
    assert.doesNotMatch(html,/sgCopy|sgQuestion/)
    const notice=html.match(/class="sgStatus">([^<]+)</)[1]
    assert.match(ui.text(notice),/AI/)
    assert.doesNotMatch(ui.text(notice),/kiểm tra|hiển thị/)
  }
})

test('a late AI result cannot replace another revision, an open draft or a different case',()=>{
  const c=row('SME1091',{autoReview:{status:'unavailable'}})
  const ui=setup([c]),node={dataset:{sgNote:c.id,rev:'3'},innerHTML:'old'}
  ui.ctx.document.querySelector=sel=>sel==='[data-sg-note]'?node:null
  ui.field.value='my draft'
  ui.ctx.updateReview(c)
  assert.equal(node.innerHTML,'old')
  node.dataset.rev='2'
  ui.ctx.updateReview({...c,id:'SME0009'})
  assert.equal(node.innerHTML,'old')
  ui.ctx.updateReview(c)
  assert.match(node.innerHTML,/sgStatus/)
  assert.equal(ui.field.value,'my draft')
  assert.equal(ui.requests.length,0)
})

test('a revised source inflow has a signed change and does not become a new posting',()=>{
  const c=row('SME1091',{kind:'source',week:null,amount:null,entryKind:null,sourceChange:{week:3,kind:'income',delta:-250000000}})
  const ui=setup([c])
  const event=ui.text(ui.signalEvent(c.signal))
  assert.match(event,/Forecast inflow.*−250,000,000 VND.*Week 3/)
  assert.doesNotMatch(event,/New outflow/)
})

test('review shows the observed cash path, separate outcomes and three ordered checks',()=>{
  const question=(topic,n)=>({topic,en:'Question '+n+'?',vi:'Câu hỏi '+n+'?'})
  const review={status:'ready',timing:'pre_existing',effect:'lower',previousFirst:4,
    trial:{tool:'without_buffer',need:3577000000,first:4,negative:23},
    alternatives:[
      {tool:'shift_entry',amount:500000000,fromWeek:7,toWeek:9,need:3849000000,first:4,negative:23},
      {tool:'early_receipt',amount:553137000,fromWeek:5,toWeek:3,need:3849000000,first:4,negative:23}],
    path:'persistent',outlook:{drainWeek:4,drain:1611696000,closing:-3576525000,back:null},
    checks:[question('coverage',1),question('receipts',2),question('payments',3)]}
  const c=row('SME0007',{first:4,week:7,need:3849000000,negative:23,amount:500000000,
    previousNeed:3349000000,delta:500000000,autoReview:review})
  const ui=setup([c]),html=ui.radarChanges()
  assert.match(html,/Dự báo vẫn âm đến hết tuần 26/)
  assert.match(html,/does not reduce the projected need/)
  assert.match(html,/1,611,696,000 VND/)
  assert.match(html,/3\.577\.000\.000 đ/)
  assert.match(html,/Collect all weekly inflows early/)
  assert.match(html,/Week 5 → 3/)
  assert.match(html,/Hỏi trước[\s\S]*Câu hỏi 1[\s\S]*Câu hỏi 2[\s\S]*Câu hỏi 3/)
  assert.equal((html.match(/class="sgPrimary"/g)||[]).length,2)
  assert.equal(ui.requests.length,0)
  review.checks[2].vi='<script>alert(0)</script>'
  assert.doesNotMatch(ui.radarChanges(),/<script>/)
  ui.S.role='sme'
  assert.equal(ui.alertStrip(c),'')
})

test('no recovery is invented on repeated, last-week or buffer-only paths',()=>{
  const a={status:'ready',timing:'same_start',path:'late_onset',outlook:{drainWeek:null,closing:-1},
    trial:{tool:'without_buffer',need:1000000,first:26,negative:1},alternatives:[],
    checks:['coverage','receipts','payments'].map(topic=>({topic,vi:'Ví dụ?',en:'Example?'}))}
  const c=row('SME0009',{first:26,week:26,negative:1,autoReview:a})
  const ui=setup([c])
  assert.match(ui.radarChanges(),/Recovery beyond week 26 is unknown/)
  a.path='repeated';a.outlook.back=11
  assert.match(ui.radarChanges(),/negative again after recovering in week 11/)
  a.path='buffer';a.outlook.back=null;a.timing='buffer_only';c.signal.first=null
  const output=ui.radarChanges()
  assert.match(output,/dips below the buffer/)
  assert.doesNotMatch(output,/week null|tuần null|undefined/)
})

test('only the opted-in RM sees the batch action and edits show the largest signed difference',()=>{
 const ui=setup([row()])
 assert.doesNotMatch(ui.radarOverview(),/signalBatch/)
 ui.S.batchEnabled=true
 assert.match(ui.radarOverview(),/signalBatch/)
 const s={kind:'batch',batchCount:2,editedCount:1,batchChanges:[
    {week:3,kind:'income',delta:20000000},{week:6,kind:'expense',delta:-280000000}]}
 assert.match(ui.signalEvent(s),/lang="en" translate="no">Batch update · 2 entries · Outflow W6 −280,000,000 VND/)
 assert.match(ui.signalEvent(s),/lang="vi" translate="no">Cập nhật theo đợt · 2 khoản · Chi T6 −280\.000\.000 đ/)
 assert.doesNotMatch(ui.signalEvent(s),/new outflow/)
 assert.match(ui.signalEvent({...s,kind:'batch_undo'}),/Reverted batch/)
 ui.S.role='sme'
 assert.doesNotMatch(ui.radarOverview(),/signalBatch/)
})

test('batch timing comes from the full review even when the largest change was later',()=>{
  const review={status:'ready',timing:'pre_existing',batchStartWeek:4,path:'recovered',
    trial:{tool:'without_buffer',need:3858000000,first:3,negative:8},alternatives:[],
    outlook:{back:11,closing:0},checks:['payments','receipts','coverage'].map(topic=>({topic,vi:'Hỏi gì?',en:'Which receipts?'}))}
  const c=row('SME1091',{kind:'batch',entryKind:null,week:null,amount:null,batchCount:2,
    need:4735000000,delta:700000000,autoReview:review,
    batchChanges:[{week:4,kind:'expense',delta:700000000},{week:7,kind:'income',delta:850000000}]})
  const ui=setup([c]),html=ui.radarChanges()
  assert.match(html,/Dòng tiền đã âm từ tuần 3, trước thay đổi đầu tiên ở tuần 4/)
  assert.match(html,/before the first change in week 4/)
  assert.match(html,/recover in week 11/)
  assert.match(html,/4\.735\.000\.000/)
  assert.doesNotMatch(html,/null|undefined|week 7 entry|before the first change in week 7/)
  delete review.batchStartWeek
  assert.doesNotMatch(ui.alertStrip(c),/null|undefined|before the first change/)
  assert.equal(ui.requests.length,0)
})

test('rejected reviews use safe, bilingual reasons with no model text or partial review',()=>{
  for(const [reason,label] of Object.entries({timing:'timing',effect:'scenario result',path:'cash flow pattern',
        tool:'valid scenario',format:'response format',questions:'suggested questions','<script>':'available for this update'})){
    const c=row('SME1091',{autoReview:{status:'unavailable',reason}})
    const ui=setup([c]),html=ui.alertStrip(c)
    assert.match(html,/4\.335\.000\.000/)
    assert.doesNotMatch(html,/<script>|sgCopy|sgQuestion|đủ căn cứ/)
    const notice=html.match(/class="sgStatus">([^<]+)</)[1]
    assert.match(notice,/AI/)
    assert.ok(ui.text(notice).includes(label))
    assert.equal(ui.requests.length,0)
  }
})
