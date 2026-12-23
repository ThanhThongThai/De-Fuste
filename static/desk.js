// RM-only conversation. All markup and actions are local. Never interpolate HTML from a model.
const deskLabels={capacity:'Khả năng trả nợ',profile:'Thông tin',cash:'Dòng tiền',position:'Thu & chi',options:'So phương án',receivables:'Công nợ',repay:'Nguồn trả',risk:'Rủi ro',questions:'Hỏi khách',files:'Chứng từ',trial:'Mô phỏng',early:'Thu sớm',recovery:'Hòa vốn'}
const deskTools={capacity:'Khả năng trả nợ',profile:'Đọc hồ sơ',assess:'Đánh giá hồ sơ',forecast:'Dự báo 26 tuần',compare:'Đối chiếu sản phẩm',receivables:'Kiểm tra công nợ',early:'Tính chiết khấu',delay:'Thử chậm thu',partial:'Thử thiếu thu',owner:'Thử vốn tự có',defer:'Thử giãn chi',risk:'Thử sức chịu đựng',recovery:'Tính điểm hòa vốn',evidence:'Hồ sơ & chứng từ',interview:'Đối chiếu phỏng vấn',ask_customer:'Chuẩn bị trao đổi',clarify:'Trao đổi'}
function deskOpener(c){
 return `<section class="dkEmpty"><div class="dkEmblem" aria-hidden="true"><svg viewBox="0 0 156 88" fill="none"><path d="M5 64h146M5 44h146M5 24h146" stroke="#d3e6dc" stroke-dasharray="3 5"/><g fill="#b1e8d0"><rect x="20" y="50" width="11" height="24" rx="4"/><rect x="37" y="34" width="11" height="40" rx="4"/><rect x="108" y="21" width="11" height="53" rx="4"/><rect x="125" y="9" width="11" height="65" rx="4"/></g><path d="M9 55l30-31 37 30 43-44" stroke="#16826a" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/><rect x="51" y="19" width="55" height="55" rx="17" fill="#006851" stroke="#f4faf7" stroke-width="4"/><path d="M77 30c0 11 4 16 15 16-11 0-15 5-15 16 0-11-5-16-16-16 11 0 16-5 16-16Z" fill="#d4ff8f"/><path d="M91 31v7m-3.5-3.5h7" stroke="#fff" stroke-width="2" stroke-linecap="round"/></svg></div>
 <h1>Bạn đang cân nhắc điều gì?</h1><p>${esc(c.name)} · ${esc(c.industry||'')}<br>${c.profileCheck?.locked?'Hỏi về chứng từ thiếu hoặc bước xác minh tiếp theo.':'Hỏi về khoản thiếu, ngày tiền về hoặc thử thay đổi một giả định.'}</p>
 ${profileNotice(c)}${c.profileCheck?.locked?profileHints(c):''}
 ${c.canRestore?btn('labRestore','Mở phần phân tích đã lưu','History','dkText'):''}</section>`
}
function deskView(c){
 const x=S.turns.at(-1),context=signalConversation(c,!!x)
 return `<div class="desk"><header class="dkHead"><button class="dkWho" data-a="picker">${logo(c,true)}<span><b>${esc(c.name)}</b><small>${c.id} · ${esc(c.industry||'')} · ${c.scope==='chi_vpbank'?'Chỉ VPBank':'Thị trường'}</small></span>${ic('ChevronsUpDown',15)}</button><div class="row">${x||S.archived?.length?square('deskReset','ListRestart','Cuộc trò chuyện mới'):''}${c.profileCheck?.locked?square('history','History','Nhật ký'):`<button data-a="cpOpen"  title="Khả năng trả nợ" aria-label="Khả năng trả nợ" class="btn cpOpen">${ic('Calculator',17)}Khả năng trả nợ</button>${c.run?btn('ai','Báo cáo','FileText','btn dkReport'):''}${square('workTools','Ellipsis','Công cụ hồ sơ')}`}</div></header>
 <div class="deskFeed" role="log" aria-label="Hội thoại riêng với trợ lý RM"><div class="dkInner">${x?'':context}${archivedChat()}${x||S.archived?.length||context?S.turns.map((t,j)=>deskTurn(t,j,c)).join(''):deskOpener(c)}</div></div>
 <div class="dkDock"><div class="dkWidth">
 ${x?context:''}
 <div class="dkInput"><textarea rows="2" maxlength="450" id="question" aria-label="Hỏi trợ lý RM" placeholder="${x?'Hỏi tiếp hoặc thay đổi một giả định…':'Nhập câu hỏi của bạn về hồ sơ này…'}"></textarea>
 <div class="dkBar"><button data-a="config" class="dkMode">${ic('Sparkles',15)}${S.live?'Trợ lý AI':'Trợ lý tạm thời không khả dụng'}</button>
 <div class="row">${square(c.profileCheck?.locked?'profile':'docs','FolderOpen','Xem chứng từ')+square('sendChat','ArrowUp','Gửi câu hỏi','dkSend')}</div></div></div>
 <div class="dkLegal">${ic('LockKeyhole',12)} Chỉ RM xem được · Có thể phát sinh phí · Kiểm tra căn cứ trước khi tư vấn</div>
 </div></div></div>`
}
function deskStats(items){
 return `<div class="dkStats">${items.map(([label,value,cl='',more=''])=>`<div class="${cl}"><small>${esc(label)}</small><b title="${esc(more)}">${esc(value)}</b></div>`).join('')}</div>`
}
function dkRows(list){
 return `<div class="dkRows">${list.map(([k,v])=>`<div><span>${esc(k)}</span><b>${esc(v??'—')}</b></div>`).join('')}</div>`
}
function dkTable(cols,rows){
 return `<div class="dkTable"><table><thead><tr>${cols.map(s=>`<th>${esc(s)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(s=>`<td>${esc(s??'—')}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
function deskPlot(c,x,j,arr,mode){
 const w=x.pick?.[mode]|| (mode==='cash'?x.week:arr.indexOf(Math.min(...arr))+1)
 const top=Math.max(c.buffer,...arr,0),bottom=Math.min(0,...arr),diff=Math.max(1,top-bottom)
 const y=n=>Math.round(7+(top-n)*109/diff),xx=i=>10+24*i,zero=y(0),id='dk'+j+mode
 const line=arr.map((n,i)=>xx(i)+','+y(n)).join(' ')
 const tags=[0,4,9,14,19,25]
 const marks=arr.map((n,i)=>`<button class="${w===i+1?'chosen':''}" data-a="deskWeek:${j},${i+1}" title="Tuần ${i+1} · ${cash(n)}" aria-label="Tuần ${i+1}, số dư ${cash(n)}"></button>`).join('')
 return `<div class="dkChartHead"><b>Số dư cuối tuần</b><span>${ic('MousePointerClick',14)} Chọn tuần để xem</span></div>
 <div class="dkPlot"><svg viewBox="0 0 620 127" preserveAspectRatio="none" aria-hidden="true">
 <defs><clipPath id="${id}"><rect x="0" y="${zero}" width="620" height="130"/></clipPath></defs>
 <path d="M0 ${zero}H620" stroke="#9cafa8" stroke-dasharray="3 3"/><path d="M0 ${y(c.buffer)}H620" stroke="#d9a343" stroke-dasharray="5 5"/>
 ${['#009876','#d65944'].map((color,k)=>`<g ${k?'clip-path="url(#'+id+')"':''}><polygon points="10,${zero} ${line} 610,${zero}" fill="${k?'#fde9e3':'#ddf5eb'}"/><polyline points="${line}" fill="none" stroke="${color}" stroke-width="2.4" vector-effect="non-scaling-stroke" stroke-linejoin="round"/></g>`).join('')}
 <path d="M${xx(w-1)} 0V125" stroke="#425f5b" stroke-dasharray="3 3"/><circle cx="${xx(w-1)}" cy="${y(arr[w-1])}" r="4" stroke="white" stroke-width="2" fill="${arr[w-1]<0?'#c54936':'#008064'}"/></svg>
 <div class="dkMarks">${marks}</div></div><div class="dkTicks">${tags.map(i=>`<span style="left:${xx(i)/6.2}%">T${i+1}</span>`).join('')}</div>
 <div class="dkWeek"><b>Tuần ${w} <small>${reportPeriod(c,w)}</small></b>${mode==='cash'?`<span>Thu <b>${fm(c.flow[w-1])}</b></span><span>Chi <b>${fm(c.expense[w-1])}</b></span>`:`<span>Gốc <b>${fm(c.cash[w-1])}</b></span>`}<span>Còn <b class="${arr[w-1]<0?'dkBad':''}">${cash(arr[w-1])}</b></span></div>`
}
function deskPanel(x,j,c){
 const mode=x.tab||x.blocks[0],e=x.extra,b=c.run?.board||{},f=x.facts
 const schedules=()=>{
   const comparison=e.schedules
   if(!comparison)return ''
   const names=['Lịch thanh toán gốc','Chỉ thu sớm','Chỉ giãn chi','Thu sớm và giãn chi']
   return '<h4>'+esc(comparison.code)+' · '+esc(language.text('So sánh lịch thanh toán'))+'</h4>'+
     dkRows([['Thu sớm',cash(comparison.face)],['Chi phí chiết khấu',cash(comparison.cut)],['Giãn chi không phí',comparison.days+' ngày']])+
     dkTable(['Phương án','Tiền ứng','Tổng chi phí'],comparison.rows.map((row,n)=>[names[n],cash(row.debt),cash(row.total)]))
 }
 const pairs=keys=>dkRows(keys.filter(k=>f[k]).map(k=>[f[k].label,f[k].value]))
 const amt=(label,n,cl)=>[label,fm(n),cl,cash(n)]
 const note=s=>s?`<p class="dkNote">${emphasis(s)}</p>`:''
 switch(mode){
 case 'capacity':return cpCompact(e.capacity,j)
 case 'profile':return pairs(Object.keys(f))
 case 'cash':
  return deskStats([amt('Thiếu thực tế',c.deficit,'dkBad'),amt('Đệm an toàn',c.buffer),amt('Vốn cần chuẩn bị',c.need,'dkGood')])+deskPlot(c,x,j,c.cash,mode)+note((c.first?'Âm từ tuần '+c.first+' · Tổng cộng '+c.negative+' tuần âm · '+(c.back?'Trở lại không âm ở tuần '+c.back:'Chưa hồi phục trong 26 tuần'):'Không có tuần âm.')+' · Vốn cần chuẩn bị đã làm tròn lên triệu, chưa phải số vay.')
 case 'position':return pairs(['opening','receivable','payable','critical','due','expense','existing','available','loss','margin','ratio'])
 case 'options':{
   const list=e.standalone?c.products.filter(p=>e.standalone.includes(p.code)):c.products.slice(0,3)
   if(c.vp&&!list.some(p=>p.code===c.vp.code))list.push(c.vp)
   const table=e.standalone?dkTable(['Sản phẩm','Số tiền thử','Lãi + phí','Ngày nhận dự tính','Hạn trả dự tính','Khả thi'],list.map(p=>[p.code,cash(p.amount),p.cost==null?'—':cash(p.cost),p.ok&&p.amount?fmtDate(p.draw):'—',p.ok&&p.repay?fmtDate(p.repay):'—',p.fit?'Theo mô phỏng':'Chưa đạt'])):dkTable(['Sản phẩm','Số tiền thử','Lãi + phí','Kỳ hạn','Khả thi'],list.map(p=>[p.code,cash(p.amount),cash(p.cost),p.days?p.days+' ngày':'—',p.fit?'Theo mô phỏng':'Chưa đạt']))
   return `<h4>Từng sản phẩm riêng lẻ</h4>${table}
   ${f.window&&!x.leadRefs?.includes('window')&&!x.reasoning.some(r=>r.text.includes(f.window.value))?note(f.window.value):''}
   ${note(c.comparison)}${schedules()}${list.map(p=>`<details><summary>${esc(p.bank+' · '+p.product)}</summary>${dkRows([['Trần tài trợ',cash(p.cap)],['Lãi suất năm / phí',pc(p.rate)+' / '+pc(p.fee)],['Dự kiến nhận sau',p.lag+' ngày'],['Kỳ hạn',p.days?p.days+' ngày':'—'],['Ngày nhận → hạn trả',fmtDate(p.draw)+' → '+fmtDate(p.repay)],['Bảo đảm',p.collateral],['Chứng từ',p.proof],['Điều kiện',p.issues?.join(' · ')||p.reason]])}</details>`).join('')}
   ${b.best&&!e.schedules?`<h4>Tổ hợp có chi phí thấp nhất trong các phương án đạt</h4>${pairs(['shift','move','face','discount','owner','debt','code','total'])}`:''}
   ${b.deferOnly?note(b.deferOnly.description+' Vẫn cần chuẩn bị '+cash(b.deferOnly.need)+'.'):''}`
 }
 case 'receivables':return pairs(['confirmed','invoices','difference'])+note(c.conflict?'Hai tổng chưa khớp. Kiểm tra phạm vi và ngày chốt trước khi dùng.':'')+dkTable(['Hóa đơn','Hạn thu','Giá trị','Xác nhận'],c.arRows.map(r=>[r.label,fmtDate(r.d),cash(r.v),r.ok?'Có':'Chưa']))
 case 'repay':return pairs(['source','back','draw','repay','debt','face','shift','move'])+note(c.source?'Đối chiếu số tiền còn lại sau thu sớm với gốc, lãi, phí và các khoản chi đến hạn.':'Tuần có số dư dương chưa chứng minh được nguồn trả. Cần chứng từ khớp ngày, giá trị và bên trả tiền.')
 case 'risk':{
   const s=b.stress,w=s?.worst
   return w?note(w.title)+deskStats([['Đáy sau cú sốc','Tuần '+w.week],amt('Số dư thấp nhất',w.minimum),amt('Thiếu so với đệm',w.gap,'dkBad')])+deskPlot(c,x,j,w.cash,mode)+note('Bất lợi nhất trong '+s.checked+' tình huống đã kiểm tra. Đường so sánh gốc chưa gồm phương án tài trợ. Kịch bản thử không cho biết xác suất xảy ra.'):note('Chưa có kết quả thử sức chịu đựng.')
 }
 case 'recovery':{
   const r=e.recovery
   if(x.writer==='CALCULATION')return deskStats([['Mức giảm để hòa vốn',f.targetrate.value],amt('Cần giảm mỗi tháng',r.target),['Số tuần âm sau giảm',f.cutweeks.value,r.negative?'dkBad':'']])+pairs(['aftercut','buffer','margin','ratio'])+deskPlot(c,x,j,r.curve,mode)+note(r.method)
   return r?deskStats([['Biên gộp',pc(c.grossMargin)],['Chi phí / doanh thu',pc(c.opexRatio),'dkBad'],amt('Cần giảm mỗi tháng',r.target)])+note(r.statement)+note(r.scenario)+deskPlot(c,x,j,r.curve,mode)+note(r.method):note(x.body)
 }
 case 'trial':{
   const t=e.trial
   return schedules()+(e.schedules?'<h4>Chỉ giãn chi</h4>':'')+note(t.description)+deskStats([amt('Dự báo gốc',c.need),...(e.lastneed!=null?[amt('Lần thử trước',e.lastneed)]:[amt('Chênh lệch',t.need-c.need)]),amt('Sau thay đổi',t.need,t.need>c.need?'dkBad':'dkGood')])+deskPlot(c,x,j,t.cash,mode)+pairs(['newdeficit','newduration'])
 }
 case 'early':return dkTable(e.grid.columns,e.grid.rows)+(x.writer==='GPT'?`<details><summary>Chi tiết phép tính và ngưỡng chiết khấu</summary>${note(x.body)}</details>`:note(x.body))
 case 'questions':return e.questions?.length?dkRows(e.questions.map(t=>[t.title,t.text])):note(x.ask)
 case 'files':return (e.checks?.length?dkRows(e.checks.map(t=>[t.label,t.detail])):'')+dkRows(c.docs.map(t=>[t.name,({co_san:'Đã có',thieu:'Còn thiếu',het_han:'Hết hạn',can_cap_nhat:'Cần cập nhật'})[t.state]||t.state.replaceAll('_',' ')]))
 }
 return ''
}
function deskBlock(x,j,c){
 if(!x.blocks.length)return ''
 const chosen=x.tab||x.blocks[0]
 return `<div class="dkCard" id="deskCard${j}"><div class="dkTabs">${x.blocks.map(k=>`<button data-a="deskTab:${j},${k}" aria-pressed="${chosen===k}">${deskLabels[k]}</button>`).join('')}</div><div class="dkBody">${deskPanel(x,j,x.snapshot||c)}</div></div>`
}
function deskRefs(x,keys,title){
 const relevant=keys.filter(k=>x.facts[k])
 return relevant.length?`<details class="dkRefs"><summary>${ic('BookOpen',14)} ${title} ${ic('ChevronDown',13)}</summary>${relevant.map(k=>{const t=x.facts[k];return `<div><span>${esc(t.label)} <b>${esc(t.value)}</b></span><small>${esc(t.source)}</small></div>`}).join('')}</details>`:''
}
function recoveryDraftNotice(x,c){
 if(x.tool!=='recovery'||!x.extra?.recovery)return ''
 const rec=c.exchange?.assessment?.recovery
 let text='Phép thử trong chat không thay đổi giả định của bản nháp.'
 if(c.exchange?.active)text+=' Hãy xử lý trao đổi đang mở trước khi lập nháp.'
 else if(rec?.percent!=null){
   text+=' Nháp mới dùng mức giảm '+String(rec.percent).replace('.',',')+'%'+(rec.basis?' ('+rec.basis.toLowerCase()+')':'')+'.'
   if(x.extra.recovery.percent!==rec.percent)text+=' Để đổi mức giảm, hỏi khách, kiểm tra căn cứ, xác nhận và phân tích lại.'
 }else text+=' Phân tích hồ sơ để kiểm tra mức giảm dùng cho bản nháp.'
 return '<p class="dkNote" role="note">'+esc(text)+'</p>'
}
function deskTurn(x,j,c){
 const last=j===S.turns.length-1
 const preview=x.writer==='CALCULATION'
 const run=!preview&&c.run&&!x.temporary&&x.blocks.length&&!['interview','evidence','profile'].includes(x.tool)
 return `<article class="dkTurn"><div class="dkBubble">${esc(x.query)}</div>
 <div class="dkBy"><i>${ic(preview?'Calculator':'Sparkles',16)}</i><b>${preview?'Kết quả tính toán':'De Fuste'}</b><span>${deskTools[x.tool]}</span></div>
 ${preview?`<p class="dkNote" role="status">${esc(x.extra.notice)}</p>`:''}
 <div class="dkLead">${emphasis(x.lead||x.title)}</div>${x.leadRefs?.length&&!x.reasoning.length?deskRefs(x,x.leadRefs,'Xem căn cứ'):''}
 ${x.extra.caution?`<p class="dkWarn">${esc(x.extra.caution)}</p>`:''}
 ${x.carry?.length?`<div class="dkCarry">Giữ từ lượt trước · ${x.carry.map(esc).join(' · ')}</div>`:''}
 ${x.temporary?'<p class="dkWarn">Kết quả tạm tính. Bản nháp đã lưu vẫn được giữ nguyên.</p>':''}
 ${x.reasoning.length?`<p class="dkPara">${emphasis(x.reasoning[0].text)}</p>${deskRefs(x,x.reasoning[0].refs,'Xem căn cứ')}`:''}
 ${deskBlock(x,j,c)}
 ${x.extra.checksRun?.length?`<details class="dkTest"><summary>${ic('ScanSearch',16)} Kiểm tra độc lập · ${x.extra.checksRun.length}</summary>${x.extra.checksRun.map(k=>{const row=x.facts[k];return `<div><span>${esc(row.label)}</span><b>${esc(row.value)}</b><small>${esc(row.source)}</small></div>`}).join('')}</details>`:''}
 ${x.reasoning.slice(1).map(r=>`<p class="dkPara">${emphasis(r.text)}</p>${deskRefs(x,r.refs,'Xem căn cứ')}`).join('')}
 ${x.decision&&x.blocks.length&&!x.leadRefs?.includes('preparation')&&!x.reasoning.some(r=>x.facts.preparation&&r.text.includes(x.facts.preparation.value))?`<div class="dkVerdict"><b>Điều kiện tư vấn</b><span>${emphasis(x.facts.preparation?.value||x.decision)}</span></div>`:''}
 ${x.ask&&x.blocks.length?`<div class="dkAsk"><b>Gợi ý hỏi khách</b><span class="original" translate="no">${emphasis(x.ask)}</span></div>`:''}
 ${deskRefs(x,Object.keys(x.facts),'Đối chiếu toàn bộ số liệu')}
 ${last&&c.profileCheck?.locked?btn('profile','Kiểm tra hồ sơ','FileCheck2','btn'):''}
 ${last?recoveryDraftNotice(x,c):''}
 ${last&&run?`<div class="dkActions">${btn('ai','Xem báo cáo','FileText','dkText')+btn('exchange','Hỏi thêm khách','MessageCircle','dkText')+btn(c.draft?'draft':c.run.board.best&&c.need?'draftMix':'draft',c.draft?'Xem nháp':'Soạn nháp','ClipboardList','dkText')}</div>`:''}
 </article>`
}
function deskScroll(){
 const feed=$('.deskFeed'),last=$('.dkTurn:last-child')
 if(feed&&last)feed.scrollTop+=last.getBoundingClientRect().top-feed.getBoundingClientRect().top-12
}
let deskController=null
function deskStop(){deskController?.abort()}
function deskAction(a,k,el){

 if(a==='deskReset'){S.rmDrafts?.delete(S.c.id);clearConversation();render();return}
 const [j,v]=k.split(','),x=S.turns[j]
 if(!x)return
 const old=$('#deskCard'+j),s=old.querySelector('.dkTabs').scrollLeft
 if(a==='deskTab'&&x.blocks.includes(v))x.tab=v
 if(a==='deskWeek'&&Number(v)>=1&&Number(v)<=26){x.pick??={};x.pick[x.tab||x.blocks[0]]=Number(v)}
 old.outerHTML=deskBlock(x,j,S.c)
 const current=$('#deskCard'+j)
 current.querySelector('.dkTabs').scrollLeft=s
 current.querySelector('[data-a="'+el.dataset.a+'"]')?.focus({preventScroll:true})
}
async function deskSend(q){
 chatRemoveError()
 S.rmDrafts?.delete(S.c.id)
 const context=S.c,id=++epoch,controller=new AbortController(),begin=performance.now()
 deskController=controller;loading=true
 const endClock=runClock(begin),feed=$('.deskFeed')
 const pending=()=>epoch===id&&context===S.c&&S.page==='chat'
 const timer=setTimeout(()=>controller.abort(),135000)
 try{
  $('.dkEmpty')?.remove()
  $('.dkInner').insertAdjacentHTML('beforeend',`<article class="dkTurn"><div class="dkBubble">${esc(q)}</div><div class="dkPending" role="status">${inlinePending('Đang kết nối')}<div class="dkTrack"><i></i><i></i><i></i></div><b id="dkProgress"></b></div></article>`)
  $('.dkNext')?.remove();$('#question').value='';$('#question').disabled=true
  $('[data-a="sendChat"]').outerHTML=square('deskStop','X','Dừng chờ phản hồi','dkSend')
  feed.scrollTop=feed.scrollHeight
  if(context.profileCheck?.locked){
    const data=await post('v6/chat',{profileOnly:true,question:q,live:true},controller.signal)
    if(!pending()||data.rev!==context.rev)return
    S.turns.push(profileTurn(context,q,data.checks))
    storeTranscript()
    connection().catch(()=>{})
    render()
    if(innerWidth>700)$('#question')?.focus({preventScroll:true})
    return
  }
  const res=await fetch('/api/desk',{method:'POST',headers:{'Accept-Language':globalThis.document?.documentElement?.lang||'vi','Content-Type':'application/json','X-Von-Kip':'1'},body:JSON.stringify({id:context.id,rev:context.rev,question:q,live:true,deep:true,reset:!S.turns.length&&!S.archived?.length}),signal:controller.signal})
  let output=null
  if(!res.ok){
   const data=await res.json().catch(()=>({}))
   throw Object.assign(Error(typeof data.detail==='string'?data.detail:'Kiểm tra lại nội dung câu hỏi.'),{status:res.status})
  }
  const reader=res.body.getReader(),decoder=new TextDecoder()
  let buffer=''
  while(true){
    const {value,done}=await reader.read()
    if(!pending())return
    buffer+=decoder.decode(value,{stream:!done})
    const lines=buffer.split('\n');buffer=lines.pop()
    for(const line of lines){
     if(!line.trim())continue
     const entry=JSON.parse(line)
     if(entry.kind==='error')throw Object.assign(Error(entry.text),{status:entry.status})
     if(entry.kind==='progress'){
       $$('.dkTrack i').forEach((el,k)=>{el.className=k+1<entry.stage?'done':k+1===entry.stage?'active':''})
       $('.dkPending .dfTyping span').textContent=entry.text
       $('#dkProgress').textContent='Bước '+entry.stage+' / 3'+(entry.tool?' · '+deskTools[entry.tool]:'')
     }
     if(entry.kind==='result'){
       const t=entry.turn
       if(t?.writer==='GPT'||(t?.writer==='CALCULATION'&&t.tool==='recovery'&&t.extra?.notice&&t.extra.recovery?.curve?.length===26))output=entry
     }
    }
    if(done)break
  }
  if(!output)throw Error('Chưa nhận đủ kết quả, hãy kiểm tra lại hồ sơ.')
  connection().catch(()=>{})
  if(!pending())return
  S.c=output.case;S.journey=null;S.sim=null
  S.turns.push({...output.turn,query:q})
  storeTranscript()
  render()
  if(innerWidth>700)$('#question')?.focus({preventScroll:true})
 }catch(err){
   if(!pending())return
   if(err.status===401){clearUI();return}
   if(err.status===403||err.status===409){S.turns=[];await refresh()}else if(err.name==='AbortError'){await refresh()}else render()
   if(S.c?.id===context.id&&S.c.consent&&S.page==='chat'){
     const failure=err.name==='AbortError'?Object.assign(Error('Yêu cầu AI đã gửi có thể vẫn tính phí. Kiểm tra trước khi gửi lại.'),{name:'AbortError'}):err
     chatFailed('rm',q,failure)
   }
 }finally{clearTimeout(timer);endClock();loading=false;deskController=null}
}
