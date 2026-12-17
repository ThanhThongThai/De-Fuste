// Two authenticated views of the same record. The client never receives RM notes.
const ivStatus={idle:'Chưa bắt đầu',active:'Đang trao đổi',ready:'Chờ xác nhận',submitted:'Chờ RM rà soát',reviewed:'Đã rà soát',stopped:'Đã dừng'}
const ivActive=i=>['ready','active'].includes(i.status)
const ivPhase=i=>i.status==='ready'&&i.missing?.length?'Còn thông tin cần bổ sung':ivStatus[i.status]
const ivPill=i=>`<span class="ivFlag ${i.status}">${ivPhase(i)}</span>`
const ivMark=()=>`<span class="ivMark">${ic('Sparkles',20)}</span>`
const ivTime=s=>new Date(s).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'})
let ivWatcher
function intakeScroll(){
 ivWatcher?.disconnect()
 const p=$('#ivThread')
 if(!p)return
 p.scrollTop=p.scrollHeight
 if(typeof ResizeObserver!=='undefined'){
   let pinned=true
   p.addEventListener('scroll',()=>{pinned=p.scrollHeight-p.scrollTop-p.clientHeight<16},{passive:true})
   ivWatcher=new ResizeObserver(()=>{if(pinned)p.scrollTop=p.scrollHeight})
   ivWatcher.observe(p)
 }
}
function intakeBridge(c){
 const i=c.intake
 if(i?.status!=='reviewed')return ''
 const other=i.checks?.some(x=>x.field==='activity'&&['declared','conflict'].includes(x.status))
 const note=other?'Dự báo này chỉ phản ánh hồ sơ hiện có. Tách riêng chi phí và nguồn trả của hoạt động mới khi đánh giá.':'Số liệu bên dưới lấy từ bộ đề. Lời khai chưa xác minh được giữ riêng.'
 return `<div class="ivBridge">${ic('ScanSearch',20)}<div><b>Đối chiếu với dự báo 26 tuần</b><p>${note}</p></div>${btn('intake','Xem phiếu','','lnk','ArrowRight')}</div>`
}
function ivFacts(i,label='Thông tin đã ghi nhận'){
 const vals=Object.values(i.facts)
 return vals.length?`<details class="ivFacts" data-keep="facts" ${(i.status==='ready'&&!i.missing?.length||i.status==='submitted'&&!i.canReopen)?'open':''}><summary>${label} (${vals.length})${ic('ChevronDown',16)}</summary>
 ${vals.map(v=>`<div><span>${esc(v.label)}</span><b>${esc(v.display)}</b></div>`).join('')}</details>`:''
}
const ivSource=x=>x.manual||x.follow?'Chuyên viên':({
 profile:'De Fuste · Từ hồ sơ',opening:'De Fuste · Mở đầu',online:'De Fuste · AI trực tuyến',local:'De Fuste · Tại máy',fallback:'De Fuste · Mẫu dự phòng',rm:'Chuyên viên'
}[x.origin]||'De Fuste')
function ivThread(i,rm=false){
 const turns=i.events.map((x,id)=>{
  const msg=`<div class="ivQ"><span>${ivSource(x)}</span>${emphasis(x.prompt)}</div>`
  const own=!rm&&S.ivOwn?.session===i.started&&S.ivOwn?.turns[id]
  const changed=x.edits.some(e=>e.old!=null&&e.value!==e.old)
  return msg+`<div class="ivAnswer"><span>${rm?'Khách khai':'Bạn đã chia sẻ'}${x.approx?' · Ước tính':''}${changed?' · Có sửa':''} · ${ivTime(x.when)}</span>${emphasis(own||x.text)}</div>`
   +(rm?x.delta.filter(v=>v.old!=null).map(d=>`<div class="ivChange">${esc(d.title)}<b>${fm(d.old)} → ${fm(d.value)}</b></div>`).join(''):'')
 }).join('')
 const prompt=i.status==='active'?`<div class="ivQ ivLatest"><span>${ivSource(i)}</span>${emphasis(i.prompt)}</div>`:''
 return `<div id="ivThread" class="ivThread" aria-live="polite">${turns}${prompt}</div>`
}
function ivPending(i){
 if(!i.missing?.length)return ''
 const reason=({limit:'Phiên đã đạt giới hạn lưu trữ. Có thể gửi phần đã khai cho chuyên viên.',unclear:'Một số câu trả lời chưa đủ rõ. Bạn có thể tiếp tục bổ sung.',previous:'Phiên trước đã tạm dừng. Bạn có thể tiếp tục với những gì đã khai.',follow:'Đã ghi nhận lượt bổ sung của chuyên viên.'})[i.pauseReason]
 return `<div class="ivPending">${reason?`<p>${reason}</p>`:''}<b>Còn thiếu</b> · ${i.missing.map(esc).join(' · ')}</div>`
}
function ivClient(c,i){
 const fresh=!!c.unlinked
 if(['idle','stopped'].includes(i.status))return `<div class="ivWelcome">
 <div class="ivIntro">${ivMark()}<h1>${fresh?'Bạn đang kinh doanh<br>mặt hàng, dịch vụ gì?':'Hôm nay bạn cần<br>xoay vốn cho việc gì?'}</h1><p>${fresh?'Bạn chưa có hồ sơ liên kết. Cứ kể bằng lời của mình, chưa cần chuẩn bị đủ giấy tờ hay biết chính xác số tiền muốn vay.':'Cứ kể theo cách của bạn. Trợ lý sẽ ghi lại từng khoản để chuyên viên cùng bạn xem xét.'}</p>
 <div class="ivFlow"><span>${ic('MessageCircle')}Trò chuyện</span>${ic('ChevronRight',14)}<span>${ic('FileText')}Xem lại</span>${ic('ChevronRight',14)}<span>${ic('Users')}Gặp chuyên viên</span></div></div>
 <section><h2>Trước khi bắt đầu</h2><p>Chuyên viên thấy tóm tắt từng lượt. Bạn có thể sửa, bỏ qua hoặc dừng và xóa phiên trước khi gửi. Khi bạn xác nhận, chuyên viên có thể xem và in bản tổng hợp.${S.live?(fresh?' AI trực tuyến nhận từ khóa đã lọc từ lời khai.':' AI trực tuyến nhận từ khóa, ngành, quy mô, thời gian hoạt động và tình trạng chứng từ.')+' Số tiền và ngày được thay bằng ký hiệu. Mỗi tin có thể phát sinh phí.':''}</p>
 <label class="ivConsent"><input type="checkbox" id="ivConsent"><span>${fresh?'Tôi đồng ý chia sẻ tóm tắt thông tin kinh doanh với chuyên viên để tìm hiểu nhu cầu vốn. Phiên này chưa tra cứu CIC hay sao kê.':'Tôi đồng ý chia sẻ lời khai với chuyên viên và đối chiếu dữ liệu kinh doanh, sao kê, CIC giả lập để tư vấn vốn lưu động.'}</span></label>
 ${btn('ivStart','Bắt đầu trò chuyện','','btn primary full','ArrowRight')}
 <small>${ic('LockKeyhole',14)} Không nhập thông tin cá nhân. Chưa có quyết định tín dụng.</small></section></div>`
 const active=i.status==='active'
 return `<div class="ivClient card">
 <div class="ivChatHead">${ivMark()}<div><h2>Trao đổi nhu cầu vốn</h2><span>${ivPhase(i)} · ${fresh?'Khách mới':esc(c.id)}</span></div>${ivActive(i)?btn('ivStop',i.status==='ready'?'Làm lại':'Dừng','','lnk'):''}</div>
 ${i.identity?`<div class="ivIdentity">${ic('Building2',16)}<div><strong>${esc(c.name)}</strong> · ${esc(i.identity.kind)} · ${esc(i.identity.industry)}<small>Tên minh họa trong hồ sơ${i.facts.specialty&&i.facts.specialty.display!=='Chưa rõ'?' · Đang trao đổi về '+esc(i.facts.specialty.display.toLowerCase()):''}</small></div></div>`:''}
 ${ivThread(i)}
 <div class="ivBottom">
 ${i.status==='ready'?ivPending(i)||'<b>Kiểm tra lại thông tin trước khi gửi</b>':''}
 ${i.canReopen?`${ivPending(i)}${btn('ivReopen','Bổ sung thông tin','MessageCircle','btn primary full gapTop')}`:''}
 ${ivFacts(i)}
 ${active?`<form id="ivForm"><textarea id="ivInput" rows="2" maxlength="450" placeholder="Nhắn theo cách của bạn…" aria-label="Trả lời phỏng vấn"></textarea><button class="ivSend" type="submit" aria-label="Gửi tin nhắn">${ic('ArrowUp',20)}</button></form>
 <div class="ivBtns">${btn('ivSkip','Bỏ qua câu này','','lnk')}${!i.follow&&!i.awaitingUpdate&&Object.keys(i.facts).length?btn('ivSubmit','Xem lại và gửi','','lnk','ArrowRight'):''}</div>
 <small id="ivHint">${i.follow?'Chuyên viên đang hỏi':S.live?'AI trực tuyến có phí':'Đang dùng mẫu tại máy'} · Chỉ dùng dữ liệu giả lập.</small>`:i.status==='ready'?`<div class="ivBtns">${i.canContinue?btn('ivResume','Tiếp tục trao đổi','MessageCircle',i.missing?.length?'btn primary':'btn')+btn('ivEdit','Sửa thông tin','','lnk'):''}${btn('ivSubmit',i.missing?.length?'Gửi phần đã khai':'Xác nhận và gửi','Send',i.missing?.length?'lnk':'btn primary')}</div>`:
 `<div class="ivSent">${ic('ShieldCheck',20)}<div><b>${i.status==='submitted'?'Đã chuyển chuyên viên':'Chuyên viên đã rà soát phiếu'}</b><p>${fresh?'Phiếu này chỉ ghi nhận nhu cầu. Chuyên viên cần đối chiếu hồ sơ trước khi có thể tư vấn.':c.sent?'Bạn có nội dung tư vấn mới.':'Bạn sẽ nhận tư vấn sau khi chuyên viên kiểm tra và gửi.'}</p></div></div>

 ${c.sent?btn('myadvice','Đọc tư vấn','FileText','btn primary full'):''}${i.status==='reviewed'?btn('ivAgain','Phỏng vấn mới','RefreshCcw','lnk gapTop'):''}`}
 </div></div>`
}
const ivStateLabel={match:'Khớp',near:'Gần khớp',declared:'Tự khai',unknown:'Chưa xác minh',conflict:'Cần làm rõ'}
function ivReference(i){
 const p=i.profile
 if(!p&&i.route!=='new')return ''
 const rows=i.checks||[]
 const ordered=[...rows].sort((a,b)=>(b.status==='conflict')-(a.status==='conflict'))
 const row=x=>`<div class="ivCheck"><div><b>${esc(x.label)}</b><span class="ivTag ${x.status}">${ivStateLabel[x.status]}</span></div><p>${esc(x.detail)}</p></div>`
 return `<section class="ivReference">
 ${i.route==='new'?`<div class="ivRefIntro"><strong>${ic('Users',16)} Khách mới</strong><span>Chưa liên kết hồ sơ</span></div>
 <p class="ivDocGap">Chỉ có lời khai. Cần xác minh trước khi lập dự báo.</p>`:`<div class="ivRefIntro"><strong>${ic('Building2',16)} ${esc(p.industry)}</strong><span>${p.months} tháng · ${p.staff} nhân sự</span></div>
 <p class="ivDocGap">${i.link==='account'?'Đã có tài khoản VPBank trong dữ liệu mẫu':'Chưa xác định quan hệ với VPBank'}</p>
 ${p.missing.length?`<p class="ivDocGap">Còn thiếu <b>${esc(p.missing.join(' · '))}</b></p>`:''}
 ${p.pending.length?`<p class="ivDocGap">Đang kiểm tra <b>${esc(p.pending.join(' · '))}</b></p>`:''}
 `}
 ${ordered.slice(0,2).map(row).join('')}
 ${ordered.length>2?`<details data-keep="cross" class="ivCheckMore"><summary>Xem thêm ${ordered.length-2} mục đối chiếu ${ic('ChevronDown',14)}</summary>${ordered.slice(2).map(row).join('')}</details>`:''}
 </section>`
}
function ivRM(c,i){
 const has=i.events.length>0,done=i.status==='reviewed',waiting=i.status==='submitted'
 const recent=[...i.events].reverse().find(x=>x.delta.length>0)
 const metric=(k,x)=>`<details data-keep="${k}"><summary><span>${esc(x.title)}</span><strong>${k==='lag'?x.value+' ngày':cash(x.value)}</strong>${ic('ChevronDown',15)}</summary><p>${emphasis(x.why)}</p></details>`
 const metrics=['gap','lag','sales','balance','stock','variance'].filter(k=>i.metrics?.[k])
 const final=!!i.report?.live
 const actions=`${btn('history','Nhật ký','History','lnk')}${(ivActive(i)||waiting)&&!i.report?.invalid&&!i.follow&&i.canContinue?btn('ivFollow','Hỏi bổ sung','MessageCircle'):''}
 ${waiting&&!i.report?.invalid?btn('ivReview','Rà soát phiếu','FileCheck2','btn primary'):done&&!c.unlinked?btn('lab','Phân tích 26 tuần','','btn primary','ArrowRight'):''}`
 const empty=`<div class="ivWait">${ivMark()}<h2>Chờ khách bắt đầu</h2><p>Khi khách đồng ý chia sẻ, từng câu trả lời sẽ được tóm tắt tại đây.</p>
 <details><summary>Cách thử bằng hai tài khoản</summary><p>Mở cửa sổ riêng tư, vào cùng địa chỉ và đăng nhập <b>${c.unlinked?'khachmoi':c.id.toLowerCase()}</b>. Chọn Phỏng vấn. Giữ cửa sổ này để theo dõi.</p></details></div>`
 const rows=done&&i.compare.length?`<div class="ivCompare"><h3>Đối chiếu với dữ liệu mẫu</h3>${i.compare.map(x=>`<div><span>${esc(x.label)}</span><b>${x.delta?'Lệch '+cash(Math.abs(x.delta)):'Khớp số tiền'}</b></div><p>Khách khai ${cash(x.reported)} · Hồ sơ ${cash(x.base)}</p>`).join('')}<p>Kiểm tra cùng kỳ và phạm vi trước khi sử dụng.</p></div>`:''
 const highlights=has?`<div class="ivKPIs">
 ${[['Muốn vay',i.facts.need?.display],['Ngày cần tiền',i.facts.due?.display],['Tiền sẵn có',i.facts.cash?.display]].map(([k,v])=>`<div><span>${k}</span><strong>${esc(v||'Chưa rõ')}</strong></div>`).join('')}</div>`:''
 const notes=i.notes||[]
 return `<div class="ivRm">
 <div class="ivTitle">${i.locked?`<div>${logo(c)}<div><h1>${esc(c.name)}</h1><p>${c.unlinked?'Tiếp nhận lần đầu':c.id+' · Tên minh họa'} · Phỏng vấn nhu cầu vốn</p></div></div>`:'<h2>Phỏng vấn nhu cầu vốn</h2>'}<div class="row">${actions}</div></div>
 ${highlights}
 <div class="ivBoard"><section class="card ivLog"><div class="ivHeading"><h2>${ic('MessageCircle',18)} Hội thoại</h2>${ivPill(i)}</div>
 ${i.status==='idle'||i.status==='stopped'?empty:ivThread(i,true)}
 <div class="ivPrivacy">${ic('ShieldCheck',15)} Chỉ hiển thị lời khai đã chuẩn hóa.</div></section>
 <div class="ivColumn">${rpPreview(i)}${final?`<section class="card ivAnalysis">
 <div class="ivHeading"><h2>${ic('ScanSearch',18)} ${c.unlinked?'Thông tin tự khai':'Đối chiếu hiện tại'}</h2></div>
 ${ivReference(i)}${rows?`<div class="ivContent">${rows}</div>`:''}</section>`:`<section class="card ivAnalysis"><div class="ivHeading"><h2>${ic('Sparkles',18)} Nhận định cho RM</h2>${i.route?`<span class="ivLegend">${({new:'Tiếp nhận mới',partial:'Hồ sơ cần bổ sung',known:'Đã có hồ sơ'})[i.route]}</span>`:''}</div>
 ${i.status==='ready'?ivPending(i):''}
 ${i.profile||c.unlinked?ivReference(i):''}
 ${has?`<div class="ivContent">
 ${i.basis&&i.status==='active'?`<div class="ivBasis"><strong>${ic('Sparkles',15)} Vì sao hỏi điều này?</strong><p>${esc(i.basis)}</p></div>`:''}
 ${metrics.length?`<div class="ivMetrics">${metrics.map(k=>metric(k,i.metrics[k])).join('')}</div>`:''}
 ${notes.slice(0,2).map((x,j)=>reasoning(x.title,x.body,j?'why':'risk')).join('')}
 ${notes.length>2?`<details class="ivMore" data-keep="risks"><summary>Thêm ${notes.length-2} điểm cần kiểm tra</summary>${notes.slice(2).map(x=>reasoning(x.title,x.body,'why')).join('')}</details>`:''}
 ${rows}
 ${ivFacts(i,'Phiếu tự khai')}
 ${recent?`<details class="ivMore" data-keep="trail"><summary>Lịch sử nhận định</summary>${i.events.map((e,j)=>e.delta.map(d=>`<p>Lượt ${j+1} · ${esc(d.title)} <b>${d.old==null?'':fm(d.old)+' → '}${cash(d.value)}</b></p>`).join('')).join('')}</details>`:''}
 </div>`:`<div class="ivContent"><div class="ivBlank">${ic('ScanSearch',25)}<h3>Chưa có lời khai</h3><p>Chờ khách mô tả khoản chi, tiền sẵn có và lịch thu.</p></div></div>`}</section>
 ${has&&i.status!=='active'&&i.questions?.length?`<section class="ivNext"><b>${ic('MessageCircle',16)} Cần làm rõ</b><p>${esc(i.questions[0].text)}</p></section>`:''}`}
 </div></div></div>`
}
function interviewPage(c){return isCustomer()?ivClient(c,c.intake):ivRM(c,c.intake)}
async function intakeAction(a,k,c){
 if(loading||!c.intake)return
 const i=c.intake
 if((a==='ivReport'||a==='ivPrint')&&!isCustomer())return rpOpen(c,k,a==='ivPrint')
 if(a==='ivReopen')return show('Bổ sung phiếu đã gửi?', '<p>Chuyên viên sẽ chờ bạn gửi lại. Bản đã gửi vẫn được giữ để đối chiếu. Bạn có thể tiếp tục với các thông tin đã khai.</p>',btn('close','Quay lại')+btn('ivReopenYes','Tiếp tục trao đổi','MessageCircle','btn primary'))
 if(a==='ivStop')return show(i.status==='ready'?'Làm lại phỏng vấn?':'Dừng phỏng vấn?','<p>Phiếu tự khai của phiên này sẽ được xóa khỏi hai màn hình. Nhật ký chỉ giữ loại thao tác. Bạn có thể bắt đầu lại sau khi đồng ý chia sẻ.</p>',btn('close','Quay lại')+btn('ivStopYes','Dừng và xóa','','btn primary'))
 if(a==='ivAgain')return show('Mở phiên mới?','<p>Các bản tổng hợp của phiên này sẽ bị xóa trong ứng dụng. Tư vấn hiện tại hết hiệu lực. Bạn cần đồng ý lại trước khi chia sẻ.</p>',btn('close','Hủy')+btn('ivAgainYes','Tiếp tục','','btn primary'))
 if(a==='ivSubmit')return show('Xác nhận thông tin',ivPending(i)+ivFacts({...i,status:'ready',missing:[]})+'<p>Khi bạn gửi, hệ thống sẽ tổng hợp các khoản tự khai cho chuyên viên kiểm tra. Đây chưa phải quyết định tín dụng.</p>',btn('close','Quay lại')+btn('ivSubmitYes','Gửi chuyên viên','Send','btn primary'))
 if(a==='ivReview'&&c.unlinked)return show('Rà soát phiếu khách mới',ivFacts(i)+'<p>Phiếu này chỉ có lời khai. Chưa có hồ sơ tham chiếu để dự báo dòng tiền hay đề xuất khoản vay.</p><label class="ivConsent"><input type="checkbox" id="ivChecked">Tôi đã đọc phiếu và các điểm cần xác minh.</label>',btn('close','Quay lại')+btn('ivReviewYes','Hoàn tất rà soát','FileCheck2','btn primary'))
 if(a==='ivReview')return show('Rà soát phiếu tự khai',ivReference(i)+ivFacts(i)+'<p>Mở dữ liệu tham chiếu để đối chiếu. Dự báo 26 tuần chỉ chạy khi bạn bắt đầu suy luận. Lời khai được giữ riêng. Thao tác này chưa duyệt tư vấn hay khoản vay.</p><label class="ivConsent"><input type="checkbox" id="ivChecked">Tôi đã đọc phiếu và các điểm cần xác minh.</label>',btn('close','Quay lại')+btn('ivReviewYes','Mở đối chiếu','ScanSearch','btn primary'))
 if(a==='ivFollow'){
   const opts=[...i.questions,...i.evidence.filter(x=>!i.questions.some(y=>y.key===x.key)).map(x=>({key:x.key,text:x.question}))]
   const first=i.report?.live?i.report.priority:null
   if(first){
     const n=opts.findIndex(x=>x.key===first.key)
     if(n>=0)opts.splice(n,1)
     opts.unshift({key:first.key,text:first.question})
   }
   return show('Chọn câu hỏi bổ sung',`<p>Chuyên viên sẽ tiếp quản một lượt. Câu trả lời trở về phiếu tự khai để khách xem lại.</p><div class="ivChoices">${opts.map(x=>`<button data-a="ivPrompt:${x.key}">${x.key===first?.key?'<small>Ưu tiên từ bản tổng hợp</small>':''}${esc(x.text)}</button>`).join('')}</div>`,btn('close','Hủy'))
 }
 const act={ivStart:'start',ivAgainYes:'reset',ivStopYes:'stop',ivAnswer:'answer',ivSkip:'answer',ivEdit:'edit',ivResume:'resume',ivReopenYes:'resume',ivSubmitYes:'submit',ivReviewYes:'review',ivPrompt:'follow'}[a]
 if(!act)return
 if(a==='ivStart'&&!$('#ivConsent')?.checked)return toast('Vui lòng đọc và đồng ý trước khi bắt đầu.')
 if(a==='ivReviewYes'&&!$('#ivChecked')?.checked)return toast('Vui lòng xác nhận đã đọc phiếu.')
 let data={action:act,checked:a==='ivReopenYes'||['start','submit','review'].includes(act)}
 if(a==='ivPrompt')data.topic=k
 const field=$('#ivInput'),send=$('.ivSend'),hint=$('#ivHint'),oldHint=hint?.textContent
 let endClock
 if(act==='answer'){
  data.text=a==='ivSkip'?'Bỏ qua':field?.value.trim()
  if(!data.text)return toast('Hãy nhập câu trả lời.')
  data.live=!!(S.live&&a==='ivAnswer'&&!i.follow)
  if(field)field.disabled=true
  if(send)send.disabled=true
  if(hint){
    hint.innerHTML=inlinePending(a==='ivSkip'?'Đang cập nhật':data.live?'AI đang đọc và soạn câu hỏi':'Đang ghi nhận câu trả lời')
    endClock=runClock(performance.now())
  }
 }
 loading=true
 try{
   const res=await post('interview',data)
   if(S.c?.id!==res.id)return
   if(act==='start'||act==='stop'||act==='reset')S.ivOwn=null
   if(a==='ivAnswer'&&isCustomer()){
     if(S.ivOwn?.session!==res.intake.started)S.ivOwn={session:res.intake.started,turns:{}}
     S.ivOwn.turns[res.intake.events.length-1]=data.text
   }
   S.c=res;S.turns=[];S.journey=null;S.sim=null
   closePanel()
   if(!isCustomer())cases=await api(groupPath('portfolio'))
   await connection();render()
   if(res.intake.fallback)toast(res.intake.notice||'Đã chuyển sang đối chiếu tại máy.')
   if(a==='ivAnswer'&&$('#ivInput')&&innerWidth>620)$('#ivInput').focus({preventScroll:true})
   if(a==='ivReviewYes')toast(c.unlinked?'Đã rà soát phiếu khách mới.':'Đã mở đối chiếu. Có thể chạy phân tích 26 tuần.')
 }catch(err){
   if($('#ivHint'))$('#ivHint').textContent=requestError(err)
   else toast(err.message)
 }finally{
   endClock?.();loading=false
   if(field)field.disabled=false
   if(send)send.disabled=false
   if(hint?.querySelector('.dfTyping'))hint.textContent=oldHint
 }
}
