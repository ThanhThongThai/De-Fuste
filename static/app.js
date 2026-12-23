let S={},cases=[],epoch=0,loading=false,debounce
const cashLabel=cash
const askTable=rows=>`<div class="askTable">${rows.map(([a,b,cl])=>row(`<span>${esc(a)}</span>`,`<b class="${cl||''}">${esc(b)}</b>`)).join('')}</div>`
function reset(){
 S={page:'home',group:'all',cat:'all',q:'',pg:1,sort:0,horizon:26,scenario:'base',sim:null,turns:[],early:{amount:2000,discount:100,upfront:false}}
 cases=[];epoch++
}
reset()
const elapsed=start=>Math.floor((performance.now()-start)/1000)+' giây'
function runClock(start){
 const tick=setInterval(()=>$$('[data-elapsed]').forEach(n=>n.textContent=elapsed(start)),1000)
 return ()=>clearInterval(tick)
}
function inlinePending(label){
 return `<div class="dfTyping" role="status"><i aria-hidden="true"><b></b><b></b><b></b></i><span>${esc(label)}</span><small data-elapsed>0 giây</small></div>`
}
function requestError(err){
 if(err.name==='TimeoutError')return 'Chờ phản hồi quá lâu. Yêu cầu chưa được xác nhận.'
 if(err instanceof TypeError&&/fetch|network|load failed/i.test(err.message))return 'Mất kết nối với máy chủ.'
 return err.message||'Chưa nhận được phản hồi.'
}
async function api(path,body,signal=AbortSignal.timeout(42000)){
 let r=await fetch('/api/'+path,{signal,method:body?'POST':'GET',headers:{'Accept-Language':language.code,'Content-Type':'application/json','X-Von-Kip':'1'},body:body?JSON.stringify(body):undefined,cache:'no-store'})
 const data=await r.json().catch(()=>({}))
 if(!r.ok){
  if(r.status===401&&path!=='login'){clearUI();throw Error('Vui lòng đăng nhập.')}
  if((r.status===409||data.detail==='CONSENT_REQUIRED')&&path!=='current'){closePanel();S.turns=[];S.sim=null;await refresh()}
  throw Object.assign(Error(typeof data.detail==='string'?data.detail:'Kiểm tra độ dài và nội dung tin nhắn.'),{status:r.status,field:data.field})
 }
 return data
}
function clearUI(){
 forgetTranscripts();closePanel();reset();document.body.className='';loginView()
}
const post=(a,b={},signal)=>api(a,{id:S.c.id,rev:S.c.rev,...b},signal)
const groupPath=(path,group=S.group)=>path+'?group='+group
function picker(){
 show('Chọn hồ sơ',`${groupSwitch()}<label class="search">${ic('Search',17)}<input id="pickSearch" type="search" placeholder="Mã SME hoặc tên minh họa" aria-label="Tìm hồ sơ"></label><div id="picks">${picks('')}</div>`)
}
async function changeGroup(group){
 const modal=!!$('#pickSearch')
 if(group==='new'&&!modal&&S.page==='list'&&S.newCustomer){
   Object.assign(S,{newList:true,q:'',cat:'all',pg:1})
   render()
   return $('[data-a="group:new"]')?.focus()
 }
 if(!['demo','all'].includes(group)||(group===S.group&&!S.newList))return
 loading=true
 try{
   const next=await api(groupPath('portfolio',group))
   Object.assign(S,{group,newList:false,pg:1,q:'',cat:'all',stage:null,sort:0})
   cases=next
   if(modal)picker()
   else render()
 }finally{loading=false}
}
async function connection(){
 const me=await api('me')
 if(S.login&&(S.login!==me.login||S.chatScope!==me.chatScope)){clearUI();throw Error('Tài khoản đã thay đổi. Mở lại trang.')}
 Object.assign(S,me)
 // Availability affects optional reports only. Chat never falls back to a script.
 S.live=canUseGPT(me.usage)
}
// Unsent RM text stays in this signed-in page only. A generated suggestion is
// disposable on revision change, but a manually edited question is the RM's.
function rememberQuestion(field=$('#question')){
 const c=S.c
 if(S.page!=='chat'||isCustomer()||!c?.consent||!field||field.disabled)return
 S.rmDrafts??=new Map()
 if(!field.value)return S.rmDrafts.delete(c.id)
 S.rmDrafts.set(c.id,{text:field.value,generated:field.value===field.radarDraft,rev:c.rev,grant:c.grantedAt})
}
function restoreQuestion(c){
 const d=S.rmDrafts?.get(c.id)
 if(!d||isCustomer())return
 if(!c.consent||c.unlinked||d.grant!==c.grantedAt||(d.generated&&(c.intake?.locked||d.rev!==c.rev))){
   S.rmDrafts.delete(c.id);return
 }
 const field=S.page==='chat'&&$('#question')
 if(field&&!field.value){field.value=d.text;if(d.generated)field.radarDraft=d.text}
}
async function refresh(initial=false){
 const session=S,prior=S.c,group=S.group
 await connection()
 if(S!==session||S.c!==prior||S.group!==group)return
 const c=await api('current')
 const next=!isCustomer()?await api(groupPath('portfolio')):[]
 if(S!==session||S.c!==prior||S.group!==group)return
 const field=$('#question'),focused=field&&document.activeElement===field
 if(!initial)rememberQuestion(field)
 if(c.id!==prior?.id||c.rev!==prior?.rev||c.consent!==prior?.consent||c.grantedAt!==prior?.grantedAt){
   S.labError=null;S.journey=null;S.turns=[];S.sim=null;S.scenario='base'
 }
 S.c=c
 cases=next
 if(initial){
   S.page=isCustomer()?(c.intake&&c.intake.status!=='reviewed'?'intake':'detail'):'home'

 }
 render()
 if(focused&&S.page==='chat')$('#question')?.focus({preventScroll:true})
}
function render(){
 const c=S.c
 if(!c)return clearUI()
 let html
 loadTranscript()
 if(!c.run||S.report?.key!==c.run.key)S.report=null
 if(c.pendingAnalysis&&!isCustomer()&&['detail','plans','ai'].includes(S.page))S.page='lab'
 if(c.intake?.locked&&(isCustomer()||!['home','list','queue','profile','chat','lab','intake'].includes(S.page)))
   S.page=!isCustomer()&&c.profileCheck?'profile':'intake'
 if(c.unlinked&&!['home','list','queue'].includes(S.page))S.page='intake'
 if(S.page==='profile'&&!c.profileCheck)S.page=c.unlinked?'intake':'lab'
 if(S.page==='intake'&&!c.intake&&c.consent)S.page=isCustomer()?'detail':'lab'
 if(!isCustomer()&&['home','list','queue'].includes(S.page)){
    if(S.pg>Math.ceil(filtered().length/10))S.pg=1
    html=home()
 }else if(S.page==='profile')html=profilePage(c)
 else if(c.unlinked)html=interviewPage(c)
 else if(!c.consent)html=`<div class="card pad locked">${ic('LockKeyhole',32)}<h2>Đã dừng phân tích</h2><p>${c.id} · Cần sự đồng ý của doanh nghiệp.</p>${btn('security','Quyền dữ liệu','ShieldCheck','btn primary')}</div>`
 else html=({intake:interviewPage,lab:labPage,detail:isCustomer()?clientDetail:detail,plans,docs,ai:rmReport,chat,exchange:exchangeView})[S.page](c)
 if(isCustomer()&&c.consent&&c.docs&&S.page!=='docs')html=profileRequests(c)+html
 $('#app').innerHTML=isCustomer()?portal(c,html):shell(c,html)
 restoreQuestion(c)
 document.title=names[S.page]+' · De Fuste'
 document.body.classList.toggle('chatPage',S.page==='chat'&&c.consent)
 document.body.classList.toggle('deskPage',S.page==='chat'&&!isCustomer()&&c.consent)
 if($('.deskFeed'))deskScroll()
 if($('#search'))$('#search').value=S.q
 const pane=$('.messages'),latest=pane?.querySelectorAll('.queryBubble')
 if(latest?.length){
   const end=latest[latest.length-1]
   pane.scrollTop=Math.max(0,end.getBoundingClientRect().top-pane.getBoundingClientRect().top-12)
 }
 if($('#amount'))calculate()
 if(S.page==='intake')intakeScroll()
}
async function go(p){
 if(isCustomer()&&!['chat','docs','detail','exchange','intake'].includes(p))p='detail'
 closePanel()
 document.body.classList.remove('menuopen')
 if(['home','list','queue'].includes(p)){
   cases=await api(groupPath('portfolio'));Object.assign(S,{newList:false,pg:1,q:'',cat:'all',stage:null,sort:0})
 }
 if(p==='chat'&&S.page!=='chat')S.chatFrom=S.page
 S.page=p;S.sim=null;S.scenario='base';render();scrollTo(0,0)
}
async function openCase(id,rmPage=null){
 const data=await api('open',{id})
 S.report=null;S.journey=null;S.labError=null;S.chatFrom=null;S.turns=[];S.c=data;S.early={amount:2000,discount:100,upfront:false}
 const intake=data.intake,requested=!isCustomer()&&data.signal&&rmPage
 const interview=data.unlinked||(isCustomer()&&intake&&intake.status!=='reviewed')||
   (!requested&&S.page==='queue'&&['active','submitted','ready'].includes(intake?.status))
 await go(interview?'intake':isCustomer()?'detail':requested||'chat')
 return data
}
function updateTable(){
 $('#tableBody').innerHTML=tableContents()
 $('#count').textContent=filtered().length||($('#tableBody .pfNew')?1:0)
}
function modePanel(){
 const available=canUseGPT(S.usage)
 const text=available?'Tin nhắn được xử lý bằng AI. Mỗi lần gửi có thể phát sinh phí.':'Trợ lý tạm thời không khả dụng. Bạn có thể giữ lại tin để gửi sau.'
 const reason=!S.usage.configured?'Chưa kết nối dịch vụ AI.':!available?'Đã hết lượt sử dụng.':''
 const details=isCustomer()?'':reason+(S.usage.configured&&S.usage.limit!==null?item('Lượt còn lại',Math.max(0,S.usage.limit-S.usage.calls)+' / '+S.usage.limit,'Một câu hỏi có thể cần nhiều lượt xử lý.'):'')
 show('Thông tin trợ lý',`<p>${text}</p>`+details+note('Chỉ chia sẻ thông tin cần thiết. Trợ lý không cấp tín dụng. Chuyên viên kiểm tra nội dung tư vấn trước khi gửi.'),btn('close','Đã hiểu','','btn primary'))
}
function evidence(c){
 const f=S.sim||c
 show('Nguồn và cách tính',`<p>${c.id} · ${S.sim?esc(S.sim.description):'Dự báo gốc'} · 26 tuần</p>${item('Số dư đầu kỳ',cash(c.open),'working_capital_cases · tien_kha_dung_vnd')}
 ${item('Thấp nhất · tuần '+f.low,cash(f.minimum),'Cộng thu và trừ chi từng tuần. Nguồn weekly_cashflow_forecast và điều chỉnh giả lập nếu có.')}
 ${item('Thiếu trước đệm',cash(f.deficit))}${item('Đệm an toàn',cash(c.buffer),'14 ngày chi phí tháng 30 ngày, tối thiểu 30 triệu, làm tròn nghìn.')}
 ${item('Nhu cầu sau đệm',cash(f.need),'Đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên đến triệu.')}
 ${isCustomer()?'':item('Công nợ trên hồ sơ',cash(c.confirmed))+item('Hóa đơn có xác nhận',cash(c.confirmedTotal),c.count+' hóa đơn còn số dư. Nguồn accounts_receivable.')+item('Nguồn trả nợ',c.source?`${c.source.label} · ${fmtDate(c.source.d)}`:'Chưa xác định',c.source?cash(c.source.v):'Cần thêm chứng từ.')}
 `,btn('weeks','Xem 26 tuần','CalendarDays','btn primary'))
}
function weeks(c){
 show('Thu và chi hiện tại · triệu đồng',`<p>${c.id} · Số dư đầu kỳ ${cash(c.open)}</p><div class="weekTable">${['Tuần','Thu','Chi','Số dư'].map(x=>`<b>${x}</b>`).join('')}${c.cash.map((v,i)=>`<span>${i+1}</span><span>${nfm(c.flow[i]/1e6)}</span><span>${nfm(c.expense[i]/1e6)}</span><b class="${v<0?'bad':'good'}">${nfm(v/1e6)}</b>`).join('')}</div>`,btn('close','Đóng'))
}
function security(c){
 if(c.unlinked)return show('Quyền sử dụng dữ liệu',`<p>Phiếu khách mới chưa liên kết với hồ sơ ngân hàng. Chuyên viên chỉ thấy thông tin đã chuẩn hóa sau khi khách đồng ý.</p>${item('Trạng thái',c.consent?'Đã đồng ý':'Chưa chia sẻ')}${note('Rút đồng ý sẽ xóa nội dung phiếu ở cả hai màn hình.') }`,isCustomer()&&c.consent?btn('consent','Rút đồng ý','ShieldCheck','btn primary'):btn('close','Đóng'))

 show('Quyền sử dụng dữ liệu',`${item('Hồ sơ',c.id)}${item('Người cấp',c.grantedBy)}${item('Ghi nhận',c.grantedAt)}${item('Trạng thái',c.consent?'Đồng ý':'Đã rút quyền','Môi trường thử nghiệm sử dụng dữ liệu minh họa, chưa kết nối ngân hàng hay CIC thực tế.')}${note('Khi rút quyền, phân tích dừng và bản tư vấn hiện tại bị gỡ khỏi cổng. Hệ thống giữ lịch sử thao tác.')}`,isCustomer()?btn('consent',c.consent?'Rút đồng ý':'Đồng ý sử dụng','ShieldCheck','btn primary'):btn('history','Nhật ký','History'))
}
function draftPanel(c){
 const d=c.draft
 if(!d)return
 const pending=d.status==='pending'
 show('Kiểm tra bản tư vấn',`<p role="status">${esc(statusText(c))} · ${c.id}</p>
 ${pending||d.status==='approved'?'<p class="dkNote">RM duyệt nội dung tư vấn. Quyết định cấp tín dụng thuộc quy trình riêng.</p>':''}
 <div class="prompt pre reviewCopy">${emphasis(d.text)}</div>
 ${pending?'<label class="check"><input id="checked" type="checkbox">Tôi đã kiểm tra nguồn, phạm vi và nội dung tư vấn.</label>':''}`,
 (pending||d.status==='approved'?btn('decision:reject','Trả lại'):'')+
 (pending?btn('decision:approve','Duyệt nội dung','Check','btn primary').replace('<button','<button disabled'):d.status==='approved'?btn('decision:send','Gửi vào cổng SME','Send','btn primary'):btn('newDraft','Tạo lại','FileText','btn primary')))
}
function calculate(){
 clearTimeout(debounce)
 const el=$('#earlyResult')
 let a=$('#amount'),d=$('#discount')
 S.early={amount:+a.value,discount:+d.value,upfront:$('#upfront').checked}
 const v=S.early
 $('#amountLabel').textContent=cash(v.amount*1e6)
 $('#discountLabel').textContent=nfm(v.discount/100)+'%'
 for(const x of [a,d])x.style.setProperty('--pct',x.value/x.max*100+'%')
 el.innerHTML='<p class="muted gapTop">Đang tính…</p>'
 debounce=setTimeout(async()=>{
 try{
   const x=await post('early',{early:v})
   if(!el.isConnected||v!==S.early)return
   el.innerHTML=askTable([['Thu ròng',cash(x.net)],['Chiết khấu',cash(x.cut)],['Trần ứng còn lại',cash(x.cap)],['Vốn ứng',cash(x.gross)],['Lãi và phí',cash(x.cost)],['Tổng chi phí',cash(x.total),'good'],['Số dư thấp nhất',cash(x.minimum)]])+note(x.ok&&x.bufferOK?`Giả định nhận tiền ngày ${fmtDate(x.draw)}, dùng ${x.days} ngày. Phải xác nhận phần hóa đơn còn lại.`:'Phương án vượt trần hoặc chưa giữ đủ đệm.',x.ok&&x.bufferOK?'':'amber')+(x.ok&&x.bufferOK?btn('draftEarly','Tạo nháp theo mô phỏng','FileText','btn full'):'')
 }catch(e){el.textContent=e.message}
 },160)
}
async function ask(q){
 q=q.trim()
 if(!q||loading||!S.c.consent)return
 if(!isCustomer())return deskSend(q).finally(()=>checkState())
 chatRemoveError()
 const id=++epoch,context=S.c.id
 loading=true
 const box=$('.messages'),field=$('#question'),submit=$('[data-a="sendChat"]'),endClock=runClock(performance.now())
 box.querySelector('.chatStart')?.remove()
 box.insertAdjacentHTML('beforeend',`<div class="queryBubble" id="queuedQuestion">${esc(q)}</div><div class="replyBubble" id="thinking">${aibadge()}${inlinePending('Đang trả lời…')}</div>`)
 field.value='';field.disabled=true;submit.disabled=true;box.scrollTop=box.scrollHeight
 try{
  const data=await post('v6/chat',{question:q,live:true},AbortSignal.timeout(90000))
  if(epoch!==id||S.c.id!==context||S.page!=='chat')return
  if(data.mode!=='GPT'||!data.text)throw Error('Chưa nhận được câu trả lời. Bạn có thể thử lại.')
  connection().catch(()=>{})
  S.turns.push({...data,query:data.blocked?'[Nội dung đã ẩn]':q})
  storeTranscript()
  render()
  if(innerWidth>700)$('#question').focus({preventScroll:true})
 }catch(e){
  if(epoch===id&&S.c?.id===context&&S.page==='chat'&&S.c.consent){
    $('#thinking')?.remove();$('#queuedQuestion')?.remove()
    chatFailed('customer',q,e)
  }
 }finally{
  endClock();loading=false;field.disabled=false;submit.disabled=false
  $('#thinking')?.remove();$('#queuedQuestion')?.remove()
 }
}
async function mutate(a,data){
 const c=await post(a,data)
 S.journey=null;S.c=c;S.turns=[];S.sim=null;S.scenario='base'
 closePanel()
 await connection()
 if(!isCustomer())cases=await api(groupPath('portfolio'))
 render()
 return c
}
async function act(el){
 let [a,k]=el.dataset.a.split(':'),c=S.c
 if(a==='close')return closePanel()
 if(!c)return
 if(a==='deskStop')return deskStop()
 if(a==='labStop')return labStop()
 if(a==='labFast')return labFast()
 if(loading&&a!=='security'&&a!=='consent')return toast('Đang xử lý. Vui lòng chờ một chút.')
 if(a.startsWith('signal')&&!isCustomer())return signalAction(a,k,el)
 if(a.startsWith('pf')&&!isCustomer())return profileAction(a,k,c,el)
 if(a.startsWith('msg'))return messageAction(a)
 if(a.startsWith('cp')&&!isCustomer())return cpAction(a,k,el)
 if(a.startsWith('desk')&&!isCustomer())return deskAction(a,k,el)
 if(a.startsWith('report')&&!isCustomer()&&c.run)return reportAction(a,k,c,el)
 if(a.startsWith('iv'))return intakeAction(a,k,c)
 if(a.startsWith('lab')&&a!=='lab'&&!isCustomer())return labAction(a,k,c)
 if((a==='lab'||a==='chat')&&!casePage()){await openCase(c.id);if(a==='lab'&&S.page==='chat')return go('lab');return}
 if(Object.hasOwn(names,a))return go(a)
 if(['xAsk','xReply','xAttach','xAccept','xReturn','xCancel','xMore','xTopic','xKind','xPrefill'].includes(a))return exchangeAction(a,k,c)
 switch(a){
 case 'recoveryChat':await go('chat');$('#question').value=language.text('Nếu giảm chi phí 20% thì có hòa vốn không?');$('#question').focus();return
 case 'logout':await api('logout',{});return clearUI()
 case 'collapse':document.body.classList.toggle(innerWidth<=960?'menuopen':'collapsed');return
 case 'refresh':closePanel();S.labError=null;return refresh()
 case 'workTools':return caseTools(c)
 case 'backChat':return go(S.chatFrom||(isCustomer()?'detail':'lab'))
 case 'open':case 'switch':return openCase(k)
 case 'picker':return picker()
 case 'group':return changeGroup(k)
 case 'reset':return go('list')
 case 'distribution':case 'filter':return show('Lọc theo mức độ',pickrow('cat:all',ic('Users'),'Tất cả','Bỏ lọc')+Object.entries(cats).map(([j,[t,col]])=>pickrow('cat:'+j,`<i class="dot" style="background:${col}"></i>`,t,byCount(j)+' hồ sơ')).join('')+note('Ưu tiên nguy cơ cơ cấu hoặc không phục hồi, sau đó âm tuần đầu, các ca còn cần vốn và nhóm không cần vốn.'))
 case 'totals':return show('Nhu cầu sau đệm',Object.entries(cats).filter(([v])=>v!=='pending').map(([v,[n]])=>item(n,cash(cases.filter(x=>x.cat===v).reduce((s,x)=>x+s.need,0)))).join('')+note('Chỉ gồm kết quả đã lưu còn hiệu lực. Nhu cầu vốn chưa phải số tiền đề xuất vay.'))
 case 'cat':closePanel();S.cat=k;S.stage=null;S.pg=1;render();return $('.tbl').scrollIntoView()
 case 'sort':S.sort=S.sort===1?-1:1;S.pg=1;return updateTable()
 case 'pg':S.pg=+k;updateTable();return $('.tbl').scrollIntoView()
 case 'export':return location.assign(groupPath('/api/export.csv'))
 case 'evidence':return evidence(c)
 case 'weeks':return weeks(c)
 case 'config':await connection();return modePanel()
 case 'security':case 'privacy':return security(c)
 case 'consent':epoch++;await mutate('consent',{give:!c.consent});return
 case 'history':{
  const events=await api('history')
  if(S.c!==c||isCustomer())return
  const lines=events.map(x=>{
   const info=(x.info||'').replace(/^[\da-f]{64}/i,h=>'Nội dung '+h.slice(0,12))
   const detail=info&&!/GPT|LOCAL|vk-|HTTP_|[\da-f]{32,}/i.test(info)?' · '+info:''
   const who=x.login==='system'?'Hệ thống':x.login.startsWith('rm')?x.login:x.login.startsWith('sme')||x.login==='khachmoi'?'Khách hàng':'Hệ thống'
   return item(esc(x.action),esc(who),esc(rpTime(x.ts)+detail))
  }).join('')
  return show('Nhật ký · '+c.id,ivTimeline(c.consent?c.intake:null)+'<p>Tối đa 60 thao tác · Mới nhất ở trên</p>'+(lines||'Chưa có sự kiện.'))
 }
 case 'horizon':S.horizon=+k;return render()
 case 'resetScenario':case 'scenario':S.scenario=k||'base';S.sim=S.scenario==='base'?null:await post('scenario',{kind:k,value:k==='short'?70:2});return render()
 case 'whatif':{
  const x=await post('scenario',{kind:$('#simType').value,value:+$('#simNumber').value})
  $('#simulationResult').innerHTML=askTable([['Nhu cầu mới',cash(x.need)],['Số tuần âm',x.negative]])+note(esc(x.description))
  return
 }
 case 'tryRequest':{
   const r=c.request
   if(r.kind==='early'){S.early={amount:r.amount,discount:r.discount,upfront:false};await go('plans');return $('.simulation')?.scrollIntoView()}
   const z=await post('scenario',{kind:r.kind,value:r.value})
   return show('Kết quả giả định',note(esc(z.description))+item('Nhu cầu mới',cash(z.need))+item('Số tuần âm',z.negative))
 }
 case 'resetEarly':S.early={amount:2000,discount:100,upfront:false};return render()
 case 'review':case 'calcLocal':{
   return beginRun(c,a==='review'&&!!S.live,getLimits(),true)
 }
 case 'dataPanel':return dataPanel(c)
 case 'applyEvent':case 'undoEvent':{
   if(a==='applyEvent'&&!$('#eventValue').reportValidity())return
   const entry=a==='undoEvent'?{kind:'undo'}:{kind:$('#eventType').value,week:+$('#eventWeek').value,amount:+$('#eventValue').value}
   loading=true
   try{await mutate('adjust',entry);await go('lab');toast('Đã lưu. Bắt đầu suy luận để tính lại.')}finally{loading=false}
   return
 }
 case 'ack':{
   loading=true
   try{
     const updated=await post('ack')
     const next=await api(groupPath('portfolio'))
     if(S.c!==c||updated.id!==c.id)return
     if(updated.rev!==c.rev||!updated.consent)return await refresh()
     cases=next
     syncSignalRead(c,updated)
     syncInbox()
     toast(radarStage(c)==='saved'?'Đã đánh dấu đã xem.':'Đã xem. Hồ sơ vẫn ở mục Cần rà soát trên Radar.')
   }finally{loading=false}
   return
 }
 case 'draftMix':return draftPanel(await mutate('draft',{mix:true}))
 case 'explainMix':
   await go('chat')
   $('#question').value=language.text('Giải thích tổ hợp dẫn đầu và phương án dự phòng nếu giả định thất bại.')
   $('#question').focus()
   return
 case 'draft':if(c.draft)return draftPanel(c)
 case 'draftEarly':case 'newDraft':
   return draftPanel(await mutate('draft',{early:a==='draftEarly'?S.early:null}))
 case 'decision':{
   const next=await mutate('decision',{action:k,checked:!!$('#checked')?.checked})
   if(k==='approve')return draftPanel(next)
   return toast(k==='send'?'Đã gửi vào cổng SME.':'Đã trả lại bản nháp.')
 }
 case 'myadvice':if(c.sent)show('Tư vấn đã nhận',`<div class="pre" translate="no">${esc(c.sent.text)}</div>`,btn('close','Đóng'));return
 case 'request':case 'submit':case 'verify':{
   const d=c.docs.find(x=>x.code===k)
   return show(esc(d.name),note('Chỉ cập nhật trạng thái chứng từ. Không tải tệp chứa thông tin cá nhân.'),btn('confirmDoc:'+a+'_'+k,'Xác nhận','Check','btn primary'))
 }
 case 'confirmDoc':await mutate('documents',{action:k.split('_')[0],code:k.slice(k.indexOf('_')+1)});return toast('Đã cập nhật chứng từ.')
 case 'sendChat':return ask($('#question').value)
 case 'ask':return ask(el.textContent)
 case 'barWeek':return ask(language.text('Số dư tuần '+k+'?'))
 case 'restart':clearConversation();await openCase(c.id);return go('chat')
 case 'forward':await mutate('forward',{});return toast('Đã chuyển tóm tắt cho RM.')
 }
}
const picks=q=>(matchesNew(q)?pickrow('switch:'+S.newCustomer.id,ic('ClipboardList',18),'Khách mới',S.newCustomer.id,S.newCustomer.id===S.c.id):'')+
 cases.filter(x=>norm(x.id+' '+x.name).includes(norm(q))).slice(0,40).map(x=>pickrow('switch:'+x.id,logo(x),esc(x.name),x.id,x.id===S.c.id)).join('')
document.addEventListener('submit',async e=>{
 e.preventDefault()
 if(e.target.id==='ivForm')return intakeAction('ivAnswer',null,S.c).catch(err=>toast(err.message))
 if(e.target.id!=='loginForm')return
 try{
   await api('login',{login:$('#account').value,secret:$('#secret').value})
   $('#secret').value=''
   forgetTranscripts();await refresh(true)
 }catch(x){if($('#loginMsg'))$('#loginMsg').textContent=x.message;else toast(x.message)}
})
document.addEventListener('click',e=>{
 const files=$('.dfFiles[open]')
 if(files&&!files.contains(e.target))files.open=false
 const b=e.target.closest('[data-a]')
 if(!b)return
 act(b).catch(err=>toast(err.message))
})
document.addEventListener('input',e=>{
 const el=e.target
 if(el.id==='question'&&!isCustomer()){el.radarDraft=null;rememberQuestion(el)}
 if(el.id==='search'){S.q=el.value;S.pg=1;updateTable()}
 if(el.id==='pickSearch')$('#picks').innerHTML=picks(el.value)
 if(el.id==='signalSearch')signalList(1)
 if(el.id==='xChecked')$('[data-a="xAccept"]').disabled=!el.checked
 if(el.id==='checked')$('[data-a="decision:approve"]').disabled=!el.checked
 if(['amount','discount','upfront'].includes(el.id))calculate()
})
document.addEventListener('keydown',e=>{
 if(e.key==='Enter'&&e.target.id==='replyQuick'&&!e.isComposing){e.preventDefault();quickReply();return}
 if(e.key==='Escape'){
   document.body.classList.remove('menuopen')
   const files=$('.dfFiles[open]')
   if(files){files.open=false;files.querySelector('summary').focus()}
 }
 if(e.target.matches('tr[data-a]')&&['Enter',' '].includes(e.key)){e.preventDefault();e.target.click()}
 if(e.target.id==='ivInput'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();e.target.form.requestSubmit();return}
 if(e.target.id==='question'&&e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();ask(e.target.value).catch(e=>toast(e.message))}
})
document.addEventListener('pointermove',ev=>{
 let box=ev.target.closest('.chartregion')
 if(!box)return
 let rect=box.getBoundingClientRect(),L=+box.dataset.length
 let j=Math.max(0,Math.min(L-1,Math.round(((ev.clientX-rect.left)/rect.width*704-50)/632*(L-1))))
 let x=(50+j*632/(L-1))/704*rect.width
 let t=box.querySelector('.tip'),line=box.querySelector('.tipline')
 t.hidden=line.hidden=false;t.innerHTML=`Tuần ${j+1} · ${fmtDate(when(j+1))}<b>${cash(values(S.c)[j])}</b>`
 t.style.left=Math.max(0,Math.min(rect.width-t.offsetWidth,x>rect.width/2?x-t.offsetWidth-8:x+8))+'px';line.style.left=x+'px'
})
document.addEventListener('pointerout',e=>{let el=e.target.closest('.chartregion');if(el&&!el.contains(e.relatedTarget))el.querySelectorAll('.tipline,.tip').forEach(t=>t.hidden=true)})
// Keep the notification count independent of the review queue. The queue also
// includes interviews, customer replies, documents and approval tasks.
function syncInbox(){
 const waiting=cases.filter(c=>c.waiting).length
 const nav=$('.sidebar .nav[data-a="queue"]'),badge=nav?.querySelector('.badge')
 if(badge&&!waiting)badge.remove()
 else if(badge)badge.textContent=waiting
 else if(nav&&waiting)nav.insertAdjacentHTML('beforeend',`<span class="badge">${waiting}</span>`)
 const inbox=$('.sgInbox'),count=cases.filter(c=>c.alert).length
 if(inbox){
   if(!count&&document.activeElement===inbox)$('[data-a="refresh"]')?.focus({preventScroll:true})
   inbox.hidden=!count
   inbox.querySelector('b').textContent=nfm(count)
 }
}
function syncSignalRead(view,current){
 const wasUnread=view.alert&&!view.alert.seen
 const unread=current.alert&&!current.alert.seen
 const completed=chatSignal(view)?.autoReview?.status==='pending'&&chatSignal(current)?.autoReview?.status!=='pending'
 if(!!wasUnread===!!unread&&!completed)return
 // Read markers are per RM. Do not replace a loan scenario, transcript or
 // in-progress form just because this RM marked it seen in another tab.
 Object.assign(view,{signal:current.signal,alert:current.alert,radarContext:current.radarContext})
 if(completed&&current.signal)updateReview(current)
 if(wasUnread&&!unread){
   const button=$('[data-a="ack"]')
   const panel=button?.closest('.sgPanel')
   if(button&&button===document.activeElement)($('#question')||$('.sgBasis summary'))?.focus({preventScroll:true})
   button?.remove()
   panel?.classList.remove('sgChanged')
   if(panel&&radarStage(view)==='review')panel.querySelector('.sgHead').insertAdjacentHTML('beforeend','<span class="sgSeen">Đã xem · Chờ phân tích</span>')
 }
}
function notifySignals(previous){
 const old=new Map(previous.map(c=>[c.id,c]))
 const changes=cases.filter(c=>{
   const prev=old.get(c.id)
   return c.alert&&(!prev?.alert||c.signal?.when!==prev.signal?.when||c.signal?.need!==prev.signal?.need||
     c.signal&&prev.signal&&signalEvent(c.signal)!==signalEvent(prev.signal))
 })
 if(changes.length)toast('Cảnh báo dòng tiền · '+(changes.length===1?changes[0].id:nfm(changes.length)))
}
function syncPortfolioView(){
 // Only portfolio pages need a new table. Preserve search focus and cursor.
 if(casePage())syncInbox()
 else{
   const field=$('#search'),focused=field&&field===document.activeElement
   const action=document.activeElement?.closest?.('#app [data-a]')?.dataset.a
   render()
   if(focused){
     const search=$('#search')
     search?.focus({preventScroll:true})
     search?.setSelectionRange?.(field.selectionStart,field.selectionEnd)
   }else if(action)$$('#app [data-a]').find(el=>el.dataset.a===action)?.focus({preventScroll:true})
 }
 const search=$('#signalSearch')
 if(search){
   const focused=document.activeElement?.closest?.('#signalMatches button,#signalPages button')?.dataset.a
   signalList(Number(search.dataset.page)||1)
   if(focused)($$('#signalMatches button,#signalPages button').find(el=>el.dataset.a===focused)||search).focus({preventScroll:true})
 }
 if($('#pickSearch'))$('#picks').innerHTML=picks($('#pickSearch').value)
}
let checking=false
async function checkState(){
 if(!S.c||document.hidden||loading||checking)return
 checking=true
 try{
  const view=S.c,oldGroup=S.group,previous=cases
  const stale=()=>view!==S.c||loading||S.group!==oldGroup||cases!==previous
  const c=await api('current')
  if(stale())return
  if(c.id!==view.id||c.rev!==view.rev||c.grantedAt!==view.grantedAt||c.consent!==view.consent||!!c.pendingAnalysis!==!!view.pendingAnalysis){
      const iv=S.page==='intake',field=iv?'#ivInput':'#question',typed=$(field)?.value,focused=document.activeElement===$(field)
      const same=view.id===c.id&&view.consent&&c.consent&&view.grantedAt===c.grantedAt
      const opened=[...document.querySelectorAll('[data-keep][open]')].map(n=>n.dataset.keep)
      closePanel();await refresh()
      if(same&&S.c?.id===view.id&&S.c.consent&&S.c.grantedAt===view.grantedAt&&(iv||S.page==='chat')){
        if((iv||isCustomer())&&typed&&$(field)){$(field).value=typed;if(focused)$(field).focus({preventScroll:true})}
        document.querySelectorAll('[data-keep]').forEach(n=>{if(opened.includes(n.dataset.keep))n.open=true})
      }else toast('Hồ sơ đã được cập nhật.')
      if(S.c&&!isCustomer())notifySignals(previous)
      return
    }
  if(isCustomer())return
  syncSignalRead(view,c)
  const updates=await api(groupPath('updates')+'&notify=true')
  if(stale())return
  const versions=updates.versions||updates,unread=updates.unread&&new Set(updates.unread)
  if(updates.newCustomer&&updates.newCustomer.phase!==S.newCustomer?.phase){
    S.newCustomer=updates.newCustomer
    if(S.page==='list'&&(S.newList||S.q))syncPortfolioView()
  }
  const changed=cases.length!==Object.keys(versions).length||
    cases.some(x=>x.rev!==versions[x.id]||unread&&!!x.alert!==unread.has(x.id))
  // Pending AI results can complete without a financial version change.
  const pending=!casePage()&&cases.some(x=>x.signal?.autoReview?.status==='pending')
  if(!changed&&!pending)return
  const refreshed=await api(groupPath('portfolio'))
  if(stale())return
  cases=refreshed
  if(changed||refreshed.length!==previous.length||refreshed.some((x,j)=>x.id!==previous[j].id||x.rev!==previous[j].rev||x.alert!==previous[j].alert)){
    syncPortfolioView()
    notifySignals(previous)
  }else{
    for(const [j,item] of refreshed.entries())
      if(previous[j].signal?.autoReview?.status==='pending'&&item.signal&&item.signal.autoReview?.status!=='pending')updateReview(item)
  }
 }catch(e){if(S.c)toast(e.message)}finally{checking=false}
}
setInterval(checkState,6000)
setInterval(()=>{if(S.page==='intake'&&!loading)checkState()},1800)
window.addEventListener('focus',checkState)
document.addEventListener('visibilitychange',checkState)
refresh(true).catch(()=>clearUI())
