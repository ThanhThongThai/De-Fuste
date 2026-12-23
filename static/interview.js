// Two authenticated views of the same record. The client never receives RM notes.
const ivStatus={idle:'Chưa bắt đầu',active:'Đang trao đổi',ready:'Chờ xác nhận',submitted:'Chờ RM rà soát',reviewed:'Đã rà soát',stopped:'Đã dừng'}
const ivActive=i=>['ready','active'].includes(i.status)
const ivPhase=i=>i.status==='ready'?(i.missing?.length?'Có thể bổ sung':'Có thể xem lại'):ivStatus[i.status]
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
 const note=other?'Dự báo này chỉ phản ánh hồ sơ hiện có. Tách riêng chi phí và nguồn trả của hoạt động mới khi đánh giá.':'Số liệu bên dưới lấy từ hồ sơ hiện có. Lời khai chưa xác minh được giữ riêng.'
 return `<div class="ivBridge">${ic('ScanSearch',20)}<div><b>Đối chiếu với dự báo 26 tuần</b><p>${note}</p></div>${btn('intake','Xem phiếu','','lnk','ArrowRight')}</div>`
}
function ivFacts(i,label='Thông tin đã ghi nhận'){
 const vals=Object.values(i.facts)
 return vals.length?`<details class="ivFacts" data-keep="facts" ${(i.confirming||i.status==='submitted'&&!i.canReopen)?'open':''}><summary>${label} (${vals.length})${ic('ChevronDown',16)}</summary>
 ${vals.map(v=>`<div><span>${esc(v.label)}</span><b>${esc(v.display)}</b></div>`).join('')}</details>`:''
}
const ivSource=x=>x.manual||(x.follow&&!x.aside)?'Chuyên viên':({
 form:'Xác nhận nhanh',statement:'Bản tổng hợp sao kê',rm:'Chuyên viên'
}[x.origin]||'De Fuste')
function ivPreview(i){
 const p=i.ownPreview
 if(!p)return ''
 const ratio=p.bill?Math.min(100,Math.max(0,100*p.cash/p.bill)):100
 return `<div class="ivSelf"><b>Riêng đợt chi này, ${p.gap?'bạn còn thiếu '+cash(p.gap):'bạn đã có đủ tiền'}.</b>
 <div><i style="width:${ratio}%"></i></div>
 <span>Sẵn có ${cash(p.cash)} · Cần chi ${cash(p.bill)}</span>
 <small>Theo số bạn đã khai. Chưa tính khoản thu dự kiến và chi phí khác.</small></div>`
}
function ivGuide(i){
 if(!ivActive(i))return ''
 if(cpGuide(i))return cpGuide(i)
 if(i.origin==='online'||i.origin==='notice')return ''
 if(i.status==='active')return i.guide?`<div class="ivGuide"><b>Quay lại khoản cần làm rõ</b>${emphasis(i.guide)}</div>`:''
 const heading=i.reviewState==='partial'?'Mình còn thiếu một vài thông tin':i.reviewState==='verify'?'Còn điểm cần xác minh':'Bạn có thể xem lại trước khi gửi'
 const reply=i.guide||(i.missing?.length?'Bạn có thể bổ sung sau hoặc gửi phần đã khai để chuyên viên hỗ trợ.':'Bạn có thể hỏi thêm hoặc sửa ở đây. Chỉ khi bạn xác nhận, mình mới gửi phiếu cho chuyên viên.')
 const warning=i.attention?.[0]
 return `<div class="ivGuide"><b>${heading}</b>${warning?`<p>${emphasis(warning)}</p>`:''}${emphasis(reply)}</div>`
}
function ivMonthly(i){
 const m=i.monthly||i.metrics
 if(!m)return ''
 const rows=['sales','variance','stock','operatingCosts','operatingBalance','balance'].filter(k=>m[k])
 if(!rows.length)return ''
 const missing=m.balance?.missing||[]
 const calc=rows.map(k=>`<details data-keep="monthly-${k}"><summary><span>${esc(m[k].title)}</span><strong>${cash(m[k].value)}</strong>${ic('ChevronDown',15)}</summary><p>${esc(m[k].why)}</p></details>`).join('')
 const caution=i.facts.pendingRevenue||m.variance?'Cần đối chiếu kỳ và kênh thu. ':m.balance?.estimated?'Doanh thu ước theo lượng bán. ':''
 return `<section class="ivMetrics ivMonthly"><b>Thu chi tháng theo lời khai</b>${calc}
 <small>${esc(caution)}${missing.length?'Chưa tính '+missing.map(esc).join(', ')+'. ':''}Số còn lại chưa xác định mức trả góp.</small></section>`
}
function ivTimeline(i){
 if(!i?.events?.length)return ''
 const rows=i.events.map((e,j)=>{
   const updates=(e.delta||[]).map(d=>`<p>${esc(d.title)} <b>${d.old==null?'':cash(d.old)+' → '}${cash(d.value)}</b></p>`).join('')
   const changes=e.edits.filter(x=>x.old!=null&&x.value!==x.old&&typeof x.value==='number'&&typeof x.old==='number'&&!['qty','days','delayDays','operatingMonths'].includes(x.key))
   return `<div class="ivLogEvent"><small>Lượt ${j+1} · ${esc(rpTime(e.when))}</small>
    ${e.followReason?`<p>Chuyên viên hỏi bổ sung · ${esc(e.followReason)}</p>`:''}
    <p>${esc(e.text)}</p>${changes.map(x=>`<p>${esc(i.facts[x.key]?.label||'Số đã sửa')} · ${cash(x.old)} → ${cash(x.value)}</p>`).join('')}
    ${updates||'<small>Không thay đổi kết quả tính</small>'}</div>`
 }).reverse().join('')
 return `<details class="ivMore" data-keep="trail"><summary>Diễn biến phiếu · ${i.events.length} lượt</summary>${rows}</details>`
}
function ivChatFigures(i){
 const monthly=ivMonthly(i)
 if(!monthly)return ivPreview(i)
 const p=i.ownPreview
 const note=p?.gap?' · Thiếu '+cash(p.gap)+' cho đợt chi':''
 const check=i.facts.pendingRevenue||i.monthly?.variance?' · Cần đối chiếu doanh thu':''
 return `<details class="ivChatFigures"><summary>Xem cách tính${note}${check}</summary>${ivPreview(i)}${monthly}</details>`
}
// An RM follow-up selects a system question by topic. Only its label is localizable.
// The free-text reason, model answers and customer messages retain their original wording.
function ivQuestion(text,fromMenu){
 return fromMenu?esc(text):`<span class="original" translate="no">${emphasis(text)}</span>`
}
function ivThread(i,rm=false){
 const turns=i.events.map((x,id)=>{
  const msg=!x.prompt?``:`<div class="ivQ"><span>${ivSource(x)}${rm?' · Lượt '+(id+1):''}</span>${ivQuestion(x.prompt,x.manual)}${x.followReason?`<p>Lý do · <span class="original" translate="no">${esc(x.followReason)}</span></p>`:'' }</div>`
  const own=!rm&&S.ivOwn?.session===i.started&&S.ivOwn?.turns[id]
  const changed=x.edits.some(e=>e.old!=null&&e.value!==e.old)
  return msg+`<div class="ivAnswer"><span>${rm?(x.edits.length?'Khách cung cấp':'Khách'):'Bạn'}${x.approx&&x.edits.length?' · Ước tính':''}${changed?' · Có sửa':''} · ${ivTime(x.when)}</span><span class="original" translate="no">${emphasis(own||x.text)}</span></div>`
   +(rm?x.delta.filter(v=>v.old!=null).map(d=>`<div class="ivChange">${esc(d.title)}<b>${fm(d.old)} → ${fm(d.value)}</b></div>`).join(''):'')
 }).join('')
 const prompt=(i.status==='active'||i.status==='ready'&&i.origin==='online')&&i.prompt?`<div class="ivQ ivLatest"><span>${ivSource(i)}</span>${ivQuestion(i.prompt,i.follow)}${i.followReason?`<p>Lý do · <span class="original" translate="no">${esc(i.followReason)}</span></p>`:''}</div>`:''
 return `<div id="ivThread" class="ivThread" aria-live="polite">${!i.prompt&&!turns&&!rm?`<div class="ivFree">${ic('MessageCircle',24)}<b>Bạn muốn trao đổi điều gì?</b><span>Nhắn theo cách của bạn. Có thể hỏi trước, bổ sung số liệu sau.</span></div>`:''}${turns}${prompt}${rm?'':ivChatFigures(i)}${rm?'':ivGuide(i)}</div>`
}
function ivPending(i){
 if(!i.missing?.length)return ''
 const reason=({previous:'Phiên trước đã tạm dừng. Bạn có thể tiếp tục với những gì đã khai.',follow:'Đã ghi nhận lượt bổ sung của chuyên viên.'})[i.pauseReason]
 return `<div class="ivPending">${reason?`<p>${reason}</p>`:''}<b>Còn thiếu</b> · ${i.missing.map(esc).join(' · ')}</div>`
}
function ivClient(c,i){
 const fresh=!!c.unlinked
 if(['idle','stopped'].includes(i.status))return `<div class="ivWelcome">
 <div class="ivIntro">${ivMark()}<h1>${fresh?'Bạn đang kinh doanh<br>mặt hàng, dịch vụ gì?':'Hôm nay bạn cần<br>xoay vốn cho việc gì?'}</h1><p>${fresh?'Bạn chưa có hồ sơ liên kết. Cứ kể bằng lời của mình, chưa cần chuẩn bị đủ giấy tờ hay biết chính xác số tiền muốn vay.':i.quickEligible?'Bạn có thể kiểm tra nhanh số liệu sẵn có hoặc trao đổi trực tiếp với trợ lý.':'Cứ kể theo cách của bạn. Trợ lý sẽ ghi lại từng khoản để chuyên viên cùng bạn xem xét.'}</p>
 <div class="ivFlow"><span>${ic('MessageCircle')}${i.quickEligible?'Xác nhận nhanh':'Trò chuyện'}</span>${ic('ChevronRight',14)}<span>${ic('FileText')}Xem lại</span>${ic('ChevronRight',14)}<span>${ic('Users')}Gặp chuyên viên</span></div></div>
 <section><h2>Trước khi bắt đầu</h2><p>Chuyên viên thấy tóm tắt từng lượt. Bạn có thể sửa, bỏ qua hoặc dừng và xóa phiên trước khi gửi. Khi bạn xác nhận, chuyên viên có thể xem và in bản tổng hợp. ${fresh?'AI nhận từ khóa đã lọc từ lời bạn kể.':'AI nhận từ khóa đã lọc, ngành, quy mô, thời gian hoạt động và tình trạng chứng từ.'} Số tiền và ngày được thay bằng ký hiệu. Mỗi tin có thể phát sinh phí.</p>
 <label class="ivConsent"><input type="checkbox" id="ivConsent"><span>${fresh?'Tôi đồng ý chia sẻ tóm tắt thông tin kinh doanh với chuyên viên để tìm hiểu nhu cầu vốn. Tôi có thể chia sẻ tổng hợp sao kê riêng nếu muốn.':'Tôi đồng ý chia sẻ lời khai với chuyên viên và đối chiếu dữ liệu kinh doanh, sao kê, CIC giả lập để tư vấn vốn lưu động.'}</span></label>
 ${btn('ivStart',i.quickEligible?'Kiểm tra thông tin':'Bắt đầu trò chuyện','','btn primary full','ArrowRight')}
 <small>${ic('LockKeyhole',14)} Không nhập thông tin cá nhân. Chưa có quyết định tín dụng.</small></section></div>`
 if(i.quickDefaults&&S.talkSession!==i.started)return dfQuick(c,i)
 const active=ivActive(i)
 return `<div class="ivClient card">
 <div class="ivChatHead">${ivMark()}<div><h2>Trao đổi nhu cầu vốn</h2><span>${ivPhase(i)} · ${fresh?'Khách mới':esc(c.id)}</span></div>${ivActive(i)?btn('ivStop','Dừng','','lnk'):''}</div>
 ${i.identity?`<div class="ivIdentity">${ic('Building2',16)}<div><strong>${esc(c.name)}</strong> · ${esc(i.identity.kind)} · ${esc(i.identity.industry)}<small>Thông tin trong hồ sơ${i.facts.specialty&&i.facts.specialty.display!=='Chưa rõ'?' · Đang trao đổi về '+esc(i.facts.specialty.display.toLowerCase()):''}</small></div></div>`:''}
 ${i.quickDefaults?btn('ivToForm','Quay lại xác nhận nhanh','FileText','lnk dfBack'):''}
 ${ivThread(i)}
 <div class="ivBottom">
 ${i.canReopen?`${ivPending(i)}${btn('ivReopen','Bổ sung thông tin','MessageCircle','btn primary full gapTop')}`:''}
 ${ivFacts(i)}
 ${dfStatement(i)}
 ${active?`<form id="ivForm"><textarea id="ivInput" rows="2" maxlength="450" placeholder="${i.status==='ready'?'Hỏi thêm hoặc sửa thông tin…':'Nhắn theo cách của bạn…'}" aria-label="Tin nhắn của bạn"></textarea><button class="ivSend" type="submit" aria-label="Gửi tin nhắn">${ic('ArrowUp',20)}</button></form>
 <div class="ivBtns">${!i.follow&&!i.awaitingUpdate&&Object.keys(i.facts).length?btn('ivSubmit',i.status==='ready'&&i.missing?.length?'Xem phần đã khai':'Xem lại và gửi','',i.status==='ready'?'btn primary':'lnk','ArrowRight'):''}</div>
 <small id="ivHint">${i.follow?'Chuyên viên đang hỏi':!S.live?'Trợ lý tạm thời không khả dụng. Bạn có thể soạn tin và thử gửi sau.':'Bạn có thể hỏi thêm, sửa số liệu hoặc dừng bất cứ lúc nào.'}</small>`:
 `<div class="ivSent">${ic('ShieldCheck',20)}<div><b>${i.status==='submitted'?'Đã chuyển chuyên viên':'Chuyên viên đã rà soát phiếu'}</b><p>${fresh?'Phiếu này chỉ ghi nhận nhu cầu. Chuyên viên cần đối chiếu hồ sơ trước khi có thể tư vấn.':c.sent?'Bạn có nội dung tư vấn mới.':'Bạn sẽ nhận tư vấn sau khi chuyên viên kiểm tra và gửi.'}</p></div></div>

 ${c.sent?btn('myadvice','Đọc tư vấn','FileText','btn primary full'):''}${i.status==='reviewed'?btn('ivAgain','Cuộc trao đổi mới','RefreshCcw','lnk gapTop'):''}`}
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
 <p class="ivDocGap">Chưa có hồ sơ liên kết. Cần xác minh trước khi lập dự báo.</p>`:`<div class="ivRefIntro"><strong>${ic('Building2',16)} ${esc(p.industry)}</strong><span>${p.months} tháng · ${p.staff} nhân sự</span></div>
 <p class="ivDocGap">${i.link==='account'?'Đã có tài khoản VPBank trong hồ sơ':'Chưa xác định quan hệ với VPBank'}</p>
 ${p.missing.length?`<p class="ivDocGap">${i.statement?'Chứng từ gốc cần xác minh':'Còn thiếu'} <b>${esc(p.missing.join(' · '))}</b></p>`:''}
 ${p.pending.length?`<p class="ivDocGap">Đang kiểm tra <b>${esc(p.pending.join(' · '))}</b></p>`:''}
 `}
 ${ordered.slice(0,2).map(row).join('')}
 ${ordered.length>2?`<details data-keep="cross" class="ivCheckMore"><summary>Xem thêm ${ordered.length-2} mục đối chiếu ${ic('ChevronDown',14)}</summary>${ordered.slice(2).map(row).join('')}</details>`:''}
 </section>`
}
function ivRM(c,i){
 const has=i.events.length>0,done=i.status==='reviewed',waiting=i.status==='submitted'
 const timeline=ivTimeline(i)
 const metric=(k,x)=>`<details data-keep="${k}"><summary><span>${esc(x.title)}</span><strong>${k==='lag'?x.value+' ngày':cash(x.value)}</strong>${ic('ChevronDown',15)}</summary><p>${emphasis(x.why)}</p></details>`
 const metrics=['gap','lag'].filter(k=>i.metrics?.[k])
 const final=!!i.report?.live
 const rationale=final&&i.report.rationale?.brief?i.report.rationale:i.rationale
 const actions=`${btn('history','Nhật ký','History','lnk')}${final&&!i.report.invalid?btn('ivReport:'+i.report.version,'Xem bản tổng hợp','FileText'):''}${(ivActive(i)||waiting)&&!i.report?.invalid&&!i.follow&&i.canContinue?btn('ivFollow','Hỏi bổ sung','MessageCircle'):''}
 ${waiting&&!i.report?.invalid?btn('ivReview','Rà soát phiếu','FileCheck2','btn primary'):done&&!c.unlinked?btn('cpOpen','Khả năng trả nợ','Calculator')+btn('lab','Phân tích 26 tuần','','btn primary','ArrowRight'):''}`
 const empty=`<div class="ivWait">${ivMark()}<h2>Chờ khách bắt đầu</h2><p>Khi khách đồng ý chia sẻ, từng câu trả lời sẽ được tóm tắt tại đây.</p>
 </div>`
 const rows=done&&i.compare.length?`<div class="ivCompare"><h3>Đối chiếu với hồ sơ</h3>${i.compare.map(x=>`<div><span>${esc(x.label)}</span><b>${x.delta?'Lệch '+cash(Math.abs(x.delta)):'Khớp số tiền'}</b></div><p>Khách khai ${cash(x.reported)} · Hồ sơ ${cash(x.base)}</p>`).join('')}<p>Kiểm tra cùng kỳ và phạm vi trước khi sử dụng.</p></div>`:''
 const highlights=has?`<div class="ivKPIs">
 ${[i.metrics?.gap?['Thiếu riêng đợt này',cash(i.metrics.gap.value)]:['Muốn vay',i.facts.need?.display],['Hạn thanh toán',i.facts.due?.display||i.facts.dueRelative?.display],['Tiền sẵn có',i.facts.cash?.display]].map(([k,v])=>`<div><span>${k}</span><strong>${esc(v||'Chưa rõ')}</strong></div>`).join('')}</div>`:''
 const notes=i.notes||[]
 return `<div class="ivRm">
 <div class="ivTitle">${i.locked?`<div>${logo(c)}<div><h1>${esc(c.name)}</h1><p>${c.unlinked?'Tiếp nhận lần đầu':c.id} · Trao đổi nhu cầu vốn</p></div></div>`:'<h2>Trao đổi nhu cầu vốn</h2>'}<div class="row">${actions}</div></div>
 ${i.report?.changed&&final?rpWarning(i.report):''}
 <div class="ivBoard"><section class="card ivLog"><div class="ivHeading"><h2>${ic('MessageCircle',18)} Hội thoại</h2>${ivPill(i)}</div>
 ${i.status==='idle'||i.status==='stopped'?empty:ivThread(i,true)}
 <div class="ivPrivacy">${ic('ShieldCheck',15)} ${i.statement?'Chỉ hiển thị lời khai chuẩn hóa và tổng hợp sao kê.':'Chỉ hiển thị lời khai đã chuẩn hóa.'}</div></section>
 <div class="ivColumn">${has?cpChecklist(i):''}${has&&(i.metrics?.sales||i.metrics?.operatingCosts||i.metrics?.balance)?`<div class="card ivContent">${ivMonthly(i)}</div>`:''}${!final?rpPreview(i):''}${!i.report?.invalid?dfRationale(rationale,i.statement,i,i.commentary):''}${has?`<details class="dfOriginal" data-keep="numbers"><summary>Số liệu khách khai${final?` · Phiếu ${i.report.version}`:''}</summary>${highlights}${final?`<p>${emphasis(i.report.summary)}</p>`:''}</details>`:''}${final?`<section class="card ivAnalysis">
 <div class="ivHeading"><h2>${ic('ScanSearch',18)} ${c.unlinked?'Thông tin tự khai':'Đối chiếu hiện tại'}</h2></div>
 ${ivReference(i)}${rows?`<div class="ivContent">${rows}</div>`:''}</section>`:`<section class="card ivAnalysis"><div class="ivHeading"><h2>${ic('Sparkles',18)} ${rationale?'Hồ sơ đối chiếu':'Nhận định cho RM'}</h2>${i.route?`<span class="ivLegend">${({new:'Tiếp nhận mới',partial:'Hồ sơ cần bổ sung',known:'Đã có hồ sơ'})[i.route]}</span>`:''}</div>
 ${i.status==='ready'&&!rationale?ivPending(i):''}
 ${i.profile||c.unlinked?ivReference(i):''}
 ${has?`<div class="ivContent">
 ${i.basis&&i.status==='active'?`<div class="ivBasis"><strong>${ic('Sparkles',15)} Vì sao hỏi điều này?</strong><p>${esc(i.basis)}</p></div>`:''}
 ${metrics.length&&!rationale?`<div class="ivMetrics">${metrics.map(k=>metric(k,i.metrics[k])).join('')}</div>`:''}
 ${!rationale?notes.slice(0,2).map((x,j)=>reasoning(x.title,x.body,j?'why':'risk')).join(''):''}
 ${!rationale&&notes.length>2?`<details class="ivMore" data-keep="risks"><summary>Thêm ${notes.length-2} điểm cần kiểm tra</summary>${notes.slice(2).map(x=>reasoning(x.title,x.body,'why')).join('')}</details>`:''}
 ${rows}
 ${ivFacts(i,'Phiếu tự khai')}
 ${timeline}
 </div>`:`<div class="ivContent"><div class="ivBlank">${ic('ScanSearch',25)}<h3>Chưa có lời khai</h3><p>Chờ khách mô tả khoản chi, tiền sẵn có và lịch thu.</p></div></div>`}</section>
 ${!rationale&&has&&i.status!=='active'&&i.questions?.length?`<section class="ivNext"><b>${ic('MessageCircle',16)} Cần làm rõ</b><p>${esc(i.questions[0].text)}</p></section>`:''}`}
 </div></div></div>`
}
function interviewPage(c){const view=language.intakeView(c.intake);return isCustomer()?ivClient(c,view):ivRM(c,view)}
async function intakeAction(a,k,c){
 if(loading||!c.intake)return
 const i=c.intake
 if(a==='ivSubmit'){
   if(!isCustomer()||S.c!==c)return
   // A private RM note may advance the revision between polling ticks.
   // Reconcile before opening confirmation, never retry a signed submission.
   loading=true
   try{
     const latest=await api('current')
     if(S.c!==c||S.page!=='intake')return
     if(latest.id!==c.id||!latest.consent||latest.grantedAt!==c.grantedAt||
        JSON.stringify(latest.intake)!==JSON.stringify(i)){
       await refresh()
       return toast('Hồ sơ đã thay đổi. Vui lòng mở lại.')
     }
     S.c=latest
   }finally{loading=false}
 }
 if(a==='ivTalk'||a==='ivToForm'){S.talkSession=a==='ivTalk'?i.started:null;render();return}
 if(a==='ivNarrate')return dfNarrate(c)
 if(a==='ivUpload')return dfUpload()
 if(a==='ivPreview')return dfPreview(c)
 if((a==='ivReport'||a==='ivPrint')&&!isCustomer())return rpOpen(c,k,a==='ivPrint')
 if(a==='ivReopen')return show('Bổ sung phiếu đã gửi?', '<p>Chuyên viên sẽ chờ bạn gửi lại. Bản đã gửi vẫn được giữ để đối chiếu. Bạn có thể tiếp tục với các thông tin đã khai.</p>',btn('close','Quay lại')+btn('ivReopenYes','Tiếp tục trao đổi','MessageCircle','btn primary'))
 if(a==='ivStop')return show('Dừng phỏng vấn?','<p>Phiếu tự khai của phiên này sẽ được xóa khỏi hai màn hình. Nhật ký chỉ giữ loại thao tác. Bạn có thể bắt đầu lại sau khi đồng ý chia sẻ.</p>',btn('close','Quay lại')+btn('ivStopYes','Dừng và xóa','','btn primary'))
 if(a==='ivAgain')return show('Mở phiên mới?','<p>Các bản tổng hợp của phiên này sẽ bị xóa trong ứng dụng. Tư vấn hiện tại hết hiệu lực. Bạn cần đồng ý lại trước khi chia sẻ.</p>',btn('close','Hủy')+btn('ivAgainYes','Tiếp tục','','btn primary'))
 if(a==='ivSubmit')return show('Xác nhận thông tin',ivPending(i)+ivMonthly(i)+(i.attention||[]).map(t=>`<p class='ivAttention'>${emphasis(t)}</p>`).join('')+ivFacts({...language.intakeView(i),confirming:true})+dfSummary(i.statement)+'<p>Khi bạn gửi, hệ thống sẽ tổng hợp các khoản tự khai cho chuyên viên kiểm tra. Đây chưa phải quyết định tín dụng.</p>',btn('close','Quay lại')+btn('ivSubmitYes','Gửi chuyên viên','Send','btn primary'))
 if(a==='ivReview'&&c.unlinked)return show('Rà soát phiếu khách mới',ivFacts(i)+'<p>Phiếu này gồm thông tin do khách chia sẻ. Chưa có hồ sơ tham chiếu để dự báo dòng tiền hay đề xuất khoản vay.</p><label class="ivConsent"><input type="checkbox" id="ivChecked">Tôi đã đọc phiếu và các điểm cần xác minh.</label>',btn('close','Quay lại')+btn('ivReviewYes','Hoàn tất rà soát','FileCheck2','btn primary'))
 if(a==='ivReview')return show('Rà soát phiếu tự khai',ivReference(i)+ivFacts(i)+'<p>Mở dữ liệu tham chiếu để đối chiếu. Dự báo 26 tuần chỉ chạy khi bạn bắt đầu suy luận. Lời khai được giữ riêng. Thao tác này chưa duyệt tư vấn hay khoản vay.</p><label class="ivConsent"><input type="checkbox" id="ivChecked">Tôi đã đọc phiếu và các điểm cần xác minh.</label>',btn('close','Quay lại')+btn('ivReviewYes','Mở đối chiếu','ScanSearch','btn primary'))
 if(a==='ivPrompt'){
   const next=i.rationale?.brief?.next||i.rationale?.next
   const question=i.questions.find(x=>x.key===k)?.text||i.evidence.find(x=>x.key===k)?.question
   const text=next?.key===k?next.text:question
   if(!text)return toast('Hãy chọn lại câu hỏi bổ sung.')
   return show('Xác nhận câu hỏi bổ sung',`<p>${esc(text)}</p><label class="ivFollowLabel">Lý do để khách hiểu cần bổ sung gì
   <textarea id="ivReason" maxlength="240" rows="3" placeholder="Ví dụ, cần đối chiếu phần thu tiền mặt với báo cáo QR cùng kỳ."></textarea></label>
   <small>Không nhập thông tin cá nhân, số tiền hay kết luận tín dụng. Khách sẽ xem và gửi lại phiếu sau khi bổ sung.</small>
   <p id="ivReasonError" role="alert"></p>`,btn('close','Hủy')+btn('ivSendFollow:'+k,'Gửi câu hỏi','Send','btn primary'))
 }
 if(a==='ivFollow'){
   const opts=[...i.questions,...i.evidence.filter(x=>!i.questions.some(y=>y.key===x.key)).map(x=>({key:x.key,text:x.question}))]
   const summary=i.report?.live&&i.report.rationale?.brief?i.report.rationale:i.rationale
   const next=summary?.brief?.next||summary?.next
   const first=next?{key:next.key,question:next.text}:i.report?.live?i.report.priority:null
   if(first){
     const n=opts.findIndex(x=>x.key===first.key)
     if(n>=0)opts.splice(n,1)
     opts.unshift({key:first.key,text:first.question})
   }
   return show('Chọn câu hỏi bổ sung',`<p>Chuyên viên sẽ tiếp quản một lượt. Câu trả lời trở về phiếu tự khai để khách xem lại.</p><div class="ivChoices">${opts.map(x=>`<button data-a="ivPrompt:${x.key}">${x.key===first?.key?'<small>Ưu tiên từ bản tổng hợp</small>':''}${esc(x.text)}</button>`).join('')}</div>`,btn('close','Hủy'))
 }
 const act={ivQuick:'quick',ivShare:'statement',ivStart:'start',ivAgainYes:'reset',ivStopYes:'stop',ivAnswer:'answer',ivResume:'resume',ivReopenYes:'resume',ivSubmitYes:'submit',ivReviewYes:'review',ivSendFollow:'follow'}[a]
 if(!act)return
 if(a==='ivStart'&&!$('#ivConsent')?.checked)return toast('Vui lòng đọc và đồng ý trước khi bắt đầu.')
 if(a==='ivReviewYes'&&!$('#ivChecked')?.checked)return toast('Vui lòng xác nhận đã đọc phiếu.')
 let data={action:act,checked:a==='ivReopenYes'||['start','submit','review'].includes(act)}
 if(a==='ivSendFollow'){
  const field=$('#ivReason')
  if(!field)return
  data.reason=field.value.trim()
  if(data.reason.length<5){$('#ivReasonError').textContent='Hãy nêu lý do để khách biết cần bổ sung gì.';field.focus();return}
  data.topic=k
 }
 if(a==='ivQuick'){
  const form=$('#dfConfirm')
  if(!form?.reportValidity())return
  const values={}
  for(const [key,value] of new FormData(form))if(value)values[key]=['due','payday','purpose','source'].includes(key)?value:Number(value)
  data={action:act,checked:true,quick:values}
 }
 if(a==='ivShare')data={action:act,checked:true,receipt:$('[data-a="ivShare"]').dataset.receipt}
 const field=$('#ivInput'),send=$('.ivSend')
 let endClock
 if(act==='start')data.live=true
 if(act==='answer'){
  data.text=field?.value.trim()
  if(!data.text)return toast('Hãy nhập câu trả lời.')
  data.live=true
  optimisticAnswer(data.text)
  if(field){field.value='';field.disabled=true}
  if(send)send.disabled=true
  endClock=runClock(performance.now())
 }
 loading=true
 try{
   const res=await post('v6/interview',data,data.live?AbortSignal.timeout(90000):undefined)
   if(S.c?.id!==res.id)return
   if(act==='start'||act==='stop'||act==='reset')S.ivOwn=null
   if(a==='ivAnswer'&&isCustomer()){
     if(S.ivOwn?.session!==res.intake.started)S.ivOwn={session:res.intake.started,turns:{}}
     S.ivOwn.turns[res.intake.events.length-1]=data.text
   }
   S.c=res;S.turns=[];S.journey=null;S.sim=null
   if(isCustomer()){
     if(['start','stop','reset'].includes(act))S.archived=[]
     storeTranscript()
   }
   closePanel()
   if(!isCustomer())cases=await api(groupPath('portfolio'))
   render();connection().catch(()=>{})
   if(a==='ivAnswer'&&$('#ivInput')&&innerWidth>620)$('#ivInput').focus({preventScroll:true})
   if(a==='ivReviewYes')toast(c.unlinked?'Đã rà soát phiếu khách mới.':'Đã mở đối chiếu. Có thể chạy phân tích 26 tuần.')
 }catch(err){
   if(act==='answer'&&S.c?.id===c.id&&S.c?.consent&&S.c.intake?.started===i.started){
     $('#ivQueued')?.remove();$('#ivThinking')?.remove()
     chatFailed('iv',data.text,err)
   }else if(a==='ivSendFollow'&&$('#ivReasonError')){$('#ivReasonError').textContent=requestError(err)}
   else if(a==='ivShare'){closePanel();toast(err.message)}
   else if($('#ivHint'))$('#ivHint').textContent=requestError(err)
   else toast(err.message)
 }finally{
   endClock?.();loading=false
   if(field)field.disabled=false
   if(send)send.disabled=false
   $('#ivQueued')?.remove();$('#ivThinking')?.remove()
 }
}
