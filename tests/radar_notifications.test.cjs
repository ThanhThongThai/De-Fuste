const test=require('node:test')
const assert=require('node:assert/strict')
const vm=require('node:vm')
const path=require('node:path')
const fs=require('node:fs')
const source=name=>fs.readFileSync(path.join(__dirname,'../static',name+'.js'),'utf8')
const scripts=['en','language','icons','components','screens','views','insights','chat-state','desk','signals','profile'].map(source)
scripts.push(source('app').split('setInterval(checkState,')[0])

const base=id=>({id,name:'Test '+id,rev:1,consent:true,grantedAt:'g1',pendingAnalysis:true,
  cat:'pending',alert:false,waiting:false,need:null,industry:'Test',
  signal:{kind:'baseline',need:0,first:null,negative:0,asof:'2026-12-03',cat:'stable',deficit:0,buffer:30000000}})
const change=c=>({...c,rev:c.rev+1,alert:true,waiting:true,signal:{...c.signal,kind:'expense',
  entryKind:'expense',amount:300000000,week:4,first:3,negative:8,cat:'soon',
  previousNeed:4035000000,delta:300000000,need:4335000000,deficit:3457704000,buffer:877044000}})
const detail=c=>({...c,alert:c.alert?{seen:false,when:'now'}:c.signal.kind==='baseline'?null:{seen:true,when:'now'}})
function setup(page='chat',active='SME0009',locale='vi'){
  const initial=[base('SME0009'),base('SME1091')],server=structuredClone(initial),logs=[],calls=[]
  const doc={hidden:false,documentElement:{},body:{classList:{toggle(){},remove(){}}},
    addEventListener(){},querySelector:s=>els[s]||null,querySelectorAll:()=>[],activeElement:null}
  const app={set innerHTML(v){
    this.html=v
    doc.activeElement=null
    for(const id of ['search','question'])els['#'+id]=v.includes('id="'+id+'"')?{value:'',focus(){doc.activeElement=this}}:null
  }}
  let badge=null
  const count={}
  const inbox={hidden:true,querySelector:()=>count}
  const nav={querySelector:()=>badge,insertAdjacentHTML:(_,html)=>{
    badge={textContent:html.match(/>(\d+)</)[1],remove(){badge=null}}
  }}
  const els={'#app':app,title:{},'.sgInbox':inbox,'.sidebar .nav[data-a="queue"]':nav}
  const context={document:doc,localStorage:{getItem:()=>locale},sessionStorage:{getItem:()=>null},
    MutationObserver:class{observe(){}},initial,active,page,logs,testDetail:detail,scrollTo(){},innerWidth:1200,
    labPage(){},interviewPage(){},exchangeView(){},rmReport(){}}
  context.remote=async (route,body)=>{
    calls.push(route)
    if(route==='me')return {login:'rm',role:'rm',usage:{configured:true,limit:12,calls:0}}
    if(route==='open')active=body.id
    if(route==='ack'){
      const target=server.find(r=>r.id===body.id)
      assert.equal(target.rev,body.rev)
      target.alert=target.waiting=false
    }
    if(['current','open','ack'].includes(route))return structuredClone(detail(server.find(r=>r.id===active)))
    if(route.startsWith('portfolio?'))return structuredClone(server)
    if(route.startsWith('updates?'))return {versions:Object.fromEntries(server.map(c=>[c.id,c.rev])),unread:server.filter(c=>c.alert).map(c=>c.id)}
    throw Error('Unexpected '+route)
  }
  const ui=vm.runInNewContext([...scripts,
    "Object.assign(S,{page,role:'rm',login:'rm',c:testDetail(initial.find(r=>r.id===active))});cases=initial;api=remote;toast=m=>logs.push(m);render();",
    "({S,poll:checkState,getCases:()=>cases,setBusy:b=>loading=b,go,refresh,act,render,signalEvent,chatSignal,signalConversation,signalQuestions,signalCases,text:language.text})"
  ].join('\n'),context)
  return {...ui,calls,logs,els,doc,server,context,count,inbox,badge:()=>badge,html:()=>app.html,
    edit:(i=1)=>server[i]=change(server[i]),action:(a,id='SME1091',rev=2)=>ui.act({dataset:{a,case:id,rev:String(rev)}})}
}

test('invalid RM assumptions are editable and do not invite another identical paid request',()=>{
  const u=setup()
  let html
  u.els['.dkInner']={insertAdjacentHTML:(_,v)=>{html=v}}
  u.els['.deskFeed']={}
  u.context.chatFailed('rm','Dời khoản này?',{message:'Chọn một tuần < 27',status:422})
  assert.match(html,/role="alert".*Cần làm rõ/)
  assert.match(html,/Chọn một tuần &lt; 27/)
  assert.match(html,/msgEdit/)
  assert.doesNotMatch(html,/msgRetry/)
  assert.equal(u.els['#question'].value,'Dời khoản này?')
  u.context.chatFailed('rm','Dời khoản này?',{message:'Mất kết nối',status:503})
  assert.match(html,/msgRetry/)
})

test('chat tracks other cases in the selected group without interrupting or sending', async()=>{
  const u=setup()
  u.S.group='demo'
  const field=u.els['#question']
  field.value='my unfinished question'
  field.focus()
  u.edit()
  await u.poll()
  assert.deepEqual(u.calls,['current','updates?group=demo&notify=true','portfolio?group=demo'])
  assert.deepEqual(u.logs,['Cảnh báo dòng tiền · SME1091'])
  assert.equal(u.inbox.hidden,false)
  assert.equal(u.count.textContent,'1')
  assert.equal(u.badge().textContent,'1')
  assert.equal(u.els['#question'],field)
  assert.equal(u.doc.activeElement,field)
  assert.equal(u.S.c.id,'SME0009')
  assert.equal(field.value,'my unfinished question')
  await u.poll()
  assert.equal(u.logs.length,1)
  // A read in another tab of this RM does not increment the financial revision.
  u.server[1].alert=false
  u.server[1].waiting=false
  await u.poll()
  assert.equal(u.inbox.hidden,true)
  assert.equal(u.badge(),null)
  assert.equal(u.els['#question'],field)
})

test('the RM review queue, saved-case alert and editable question use the current event',async()=>{
  const u=setup('queue')
  const entry=u.edit()
  await u.poll()
  assert.match(u.html(),/data-a="open:SME1091"/)
  await u.action('open:SME1091')
  assert.match(u.html(),/sgChat/)
  assert.match(u.html(),/300\.000\.000 đ · Tuần 4/)
  assert.equal(u.els['#question'].value,'')
  await u.action('signalTopic:shift')
  assert.equal(u.els['#question'].value,'Nếu dời đúng khoản chi mới 300 triệu đồng ở tuần 4 sang tuần 6 mà không mất phí, nhu cầu vốn còn bao nhiêu?')
  assert.equal(u.doc.activeElement,u.els['#question'])
  assert.ok(!u.calls.some(p=>p.includes('desk')||p.includes('chat')))
  // Another RM analyzed this case and this RM still has an unread alert.
  Object.assign(entry,{rev:3,cat:'soon',need:entry.signal.need,canRestore:true})
  await u.poll()
  assert.equal(u.els['#question'].value,'')
  assert.equal(u.signalCases().counts.saved,1)
  assert.equal(u.signalCases().priority[0].id,entry.id)
  assert.match(u.html(),/Đã phân tích/)
  assert.doesNotMatch(u.html(),/Bản nháp và tư vấn cũ đã hết hiệu lực/)
  assert.match(u.html(),/data-a="ack"/)
  await u.action('signalTopic:shift',entry.id,2)
  assert.equal(u.els['#question'].value,'')
})

test('ack preserves the active chat, scenario and question, and does not declare a new analysis',async()=>{
  const u=setup('chat','SME1091')
  u.edit()
  await u.poll()
  u.els['#question'].value='Unsent draft'
  const turns=u.S.turns=[{query:'earlier'}],sim=u.S.sim={need:120000000}
  await u.action('ack')
  assert.equal(u.S.turns,turns)
  assert.equal(u.S.sim,sim)
  assert.equal(u.S.c.rev,2)
  assert.equal(u.S.c.alert.seen,true)
  assert.equal(u.els['#question'].value,'Unsent draft')
  assert.equal(u.signalCases().counts.review,1)
  assert.equal(u.inbox.hidden,true)
})

test('manual refresh, current case update and consent changes keep drafts isolated',async()=>{
  const u=setup('chat','SME1091')
  const field=u.els['#question']
  field.value='My own words'
  field.focus()
  await u.action('refresh')
  assert.equal(u.els['#question'].value,'My own words')
  assert.equal(u.doc.activeElement,u.els['#question'])
  u.edit()
  await u.poll()
  assert.equal(u.els['#question'].value,'My own words')
  assert.match(u.html(),/Cảnh báo dòng tiền/)
  assert.match(u.html(),/300\.000\.000/)
  await u.action('open:SME0009')
  assert.equal(u.els['#question'].value,'')
  await u.action('open:SME1091')
  assert.equal(u.els['#question'].value,'My own words')
  u.server[1].grantedAt='new consent'
  await u.poll()
  assert.equal(u.els['#question'].value,'')
})

test('new or stale source data must not silently select another entry or an invalid shift',()=>{
  for(const locale of ['vi','en']){
    const u=setup('chat','SME1091',locale)
    const s={...u.edit().signal,kind:'source',amount:null,week:null,entryKind:null,
      sourceChange:{kind:'income',week:3,delta:250400000},bankChange:{accounts:true,transactions:true},productChange:true}
    const label=u.text(u.signalEvent(s))
    assert.match(label,locale==='vi'?/Dự báo thu.*Tuần 3.*Giao dịch ngân hàng.*Dữ liệu tài khoản.*Điều kiện sản phẩm/:
      /Forecast inflow.*Week 3.*Bank transactions.*Account data.*Product terms/)
    assert.match(u.signalQuestions(s).shift[1],locale==='vi'?/250\.400\.000 đồng ở tuần 3 sang tuần 5/:/250,400,000 VND moves from week 3 to week 5/)
    assert.match(u.signalQuestions(s).verify[1],locale==='vi'?/tránh tính trùng/:/double counting/)
    for(const x of [null,{kind:'income',week:25,delta:1},{kind:'expense',week:3,delta:-200000000}]){
      assert.equal(u.signalQuestions({...s,sourceChange:x}).shift,undefined)
    }
    assert.equal(u.signalQuestions({...s,kind:'undo'}).shift,undefined)
    assert.equal(u.signalQuestions({...s,autoReview:{status:'unavailable'}}).trial,undefined)
    assert.match(u.signalQuestions({...s,autoReview:{status:'ready'}}).trial[1],/Radar/)
  }
})

test('a retained event stays in follow-up only for the authorized, matching forecast',()=>{
  const u=setup('chat','SME1091')
  const entry=u.edit()
  const first=u.signalConversation({...entry,hasHistory:false},false)
  assert.doesNotMatch(first,/Bản nháp và tư vấn cũ đã hết hiệu lực/)
  assert.match(first,/Cần phân tích trước khi tư vấn/)
  const c={...entry,signal:{...entry.signal,kind:'baseline'},radarContext:entry.signal,canRestore:true,alert:null}
  assert.match(u.signalConversation(c,true),/sgFollow/)
  assert.match(u.signalConversation(c,true),/signalTopic:shift/)
  for(const diff of [{consent:false},{intake:{locked:true}},{unlinked:true},{signal:null},
      {radarContext:{...entry.signal,need:900000000}}])assert.equal(u.signalConversation({...c,...diff},true),'')
  u.S.role='sme'
  assert.equal(u.signalConversation(c,true),'')
})

test('a hidden tab, concurrent checks, a changed group and a customer session never expose stale alerts',async()=>{
  const u=setup()
  u.edit()
  u.doc.hidden=true
  await u.poll()
  u.doc.hidden=false;u.setBusy(true)
  await u.poll();u.setBusy(false)
  assert.equal(u.calls.length,0)
  const p=u.poll()
  await u.poll()
  u.S.group='demo'
  await p
  assert.equal(u.logs.length,0)
  assert.equal(u.calls.filter(x=>x==='current').length,1)
  u.S.role='sme'
  u.calls.length=0
  await u.poll()
  assert.deepEqual(u.calls,['current'])
  assert.equal(u.logs.length,0)
})
