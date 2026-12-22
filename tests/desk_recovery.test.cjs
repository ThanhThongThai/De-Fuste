// Node's built-in test runner. No browser credentials or live endpoints.
const test = require('node:test')
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const vm = require('node:vm')

function preview() {
  const facts = {}
  for (const [k, value] of Object.entries({
    targetrate:'39,38%', cutweeks:'23 tuần', reduction:'20%', saving:'116.538.200 đ',
    aftercut:'2.649.217.800 đ', buffer:'271.922.000 đ', margin:'15,24%', ratio:'25,14%'
  })) facts[k]={label:k, value, source:'Mô phỏng'}
  return {
    writer:'CALCULATION', tool:'recovery', blocks:['recovery'], facts,
    extra:{notice:'Phần diễn giải của AI chưa qua kiểm tra.', recovery:{
      negative:23, target:229460657, curve:Array.from({length:26},(_,i)=>2-i),
      method:'Hòa vốn hoạt động chưa bảo đảm khả năng trả nợ.'
    }},
    snapshot:{cash:Array(26).fill(-100),buffer:271922000,asof:'2026-12-03'},
    lead:'Giảm 20% chi phí giúp tiết kiệm 116.538.200 đ/tháng.',
    leadRefs:['reduction','saving'], reasoning:[], decision:'Chưa nên vay để bù lỗ.',
    title:'Cần giảm khoảng 39,38% để hòa vốn.', body:'Vẫn còn 23 tuần âm.'
  }
}

async function send(turn) {
  const c={id:'SME0007',rev:1,consent:true}
  const S={role:'rm',chatScope:'tab',c,turns:[],page:'chat'}
  const nodes={'.deskFeed':{},'.dkInner':{insertAdjacentHTML(){}},'#question':{},
               '[data-a="sendChat"]':{}, '#dkProgress':{}, '.dkPending .dfTyping span':{}}
  const saved=new Map()
  const ctx={
    S, icons:{}, epoch:0, innerWidth:600, AbortController, performance, setTimeout, clearTimeout,
    TextDecoder, runClock:()=>()=>{}, inlinePending:()=>'',connection:async()=>{}, render(){},
    document:{querySelector:k=>nodes[k],querySelectorAll:()=>[],addEventListener(){}},
    sessionStorage:{setItem:(k,v)=>saved.set(k,v),getItem:k=>saved.get(k)},
    requestError:e=>e.message,
    fetch:async (url,opts)=>{
      assert.equal(url,'/api/desk')
      assert.equal(JSON.parse(opts.body).deep,true)
      const lines=[{kind:'progress',stage:3,tool:'recovery',text:'Kiểm tra'},
                   {kind:'result',turn,case:c}]
      return new Response(lines.map(x=>JSON.stringify(x)+'\n').join(''))
    }
  }
  for(const name of ['components','views','report','desk','chat-state']){
    vm.runInNewContext(readFileSync(join(__dirname,'../static/'+name+'.js'),'utf8'),ctx)
  }
  await ctx.deskSend('Giảm 20% chi phí vận hành?')
  return ctx
}

test('Advisory conditions are localizable, while the original answer and question stay intact',async()=>{
  const turn={...preview(),writer:'GPT',tool:'forecast',blocks:['position'],
    lead:'Check the forecast.',ask:'Which invoice supports this receipt?',
    decision:'Hold off on borrowing. The receipt in week 21 lacks sufficient evidence.'}
  const ctx=await send(turn)
  const html=ctx.deskTurn(ctx.S.turns[0],0,ctx.S.c)
  const verdict=html.match(/<div class="dkVerdict">.*?<\/div>/)[0]
  assert.doesNotMatch(verdict,/translate="no"/)
  assert.match(verdict,/<strong class="dfFact">week 21<\/strong> lacks sufficient evidence/)
  assert.match(html,/class="dkAsk".*translate="no">Which invoice supports this receipt\?/)
  assert.match(html,/class="dkLead">Check the forecast\./)
})

test('Verified recovery uses the chart snapshot, labels its source and survives text-only reload',async()=>{
  const ctx=await send(preview()), {S}=ctx
  assert.equal(S.failedChat,null)
  assert.equal(S.turns.length,1)
  assert.equal(S.c.run,undefined)
  const html=ctx.deskTurn(S.turns[0],0,S.c)
  assert.match(html,/Kết quả tính toán/)
  assert.match(html,/role="status">Phần diễn giải của AI chưa qua kiểm tra/)
  for(const n of ['39,38%','116.538.200 đ','23 tuần','2.649.217.800 đ','Chưa nên vay'])assert.ok(html.includes(n))
  assert.equal((html.match(/data-a="deskWeek:/g)||[]).length,26)
  assert.doesNotMatch(html,/NaN|undefined|Xem báo cáo|Soạn nháp/)
  S.turns=[]
  ctx.loadTranscript()
  const past=ctx.archivedChat()
  assert.match(past,/AI chưa qua kiểm tra/)
  assert.match(past,/39,38%/)
  assert.match(past,/Chưa nên vay/)
})

test('An error mode, another tool or a truncated calculation cannot be displayed as a verified preview',async()=>{
  for(const changed of [{writer:'FORMAT'},{tool:'compare'},{extra:{notice:'x',recovery:{curve:[]}}}]){
    const {S}=await send({...preview(),...changed})
    assert.equal(S.turns.length,0)
    assert.equal(S.failedChat.kind,'rm')
  }
})

test('Recovery preview identifies the current draft assumption without changing the turn', async()=>{
  const turn=preview()
  turn.extra.recovery.percent=20
  const ctx=await send(turn)
  const review={percent:10,basis:'Giả định mặc định'}
  const c={exchange:{assessment:{recovery:review}}}
  const notice=()=>ctx.recoveryDraftNotice(turn,c)
  assert.match(notice(),/Nháp mới dùng mức giảm 10%.*mặc định/)
  assert.match(notice(),/hỏi khách/)
  c.exchange.active={topic:'cut'}
  assert.match(notice(),/xử lý trao đổi/)
  assert.doesNotMatch(notice(),/Nháp mới dùng/)
  c.exchange.active=null
  Object.assign(review,{percent:20,basis:'Mức giảm đã được RM xác nhận'})
  assert.match(notice(),/Nháp mới dùng mức giảm 20%/)
  assert.doesNotMatch(notice(),/Để đổi mức giảm/)
  assert.equal(turn.extra.recovery.percent,20)
  assert.equal(ctx.recoveryDraftNotice({...turn,tool:'trial'},c),'')
})
