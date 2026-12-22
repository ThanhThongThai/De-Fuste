// RM-only screening. Never write screening figures into a case, analysis, draft or chat.
function signalCases(){
 const screened=activeCases().filter(c=>c.signal&&c.cat!=='intake'&&!c.intake?.locked&&!c.unlinked&&c.consent!==false)
 // Keep cases requiring explicit review separate from the wider 26-week screen.
 const priority=screened.filter(c=>c.alert||(
   S.page==='home'&&c.signal.kind==='baseline'&&c.signal.need>0
 )).sort((a,b)=>Number(!!b.alert)-Number(!!a.alert)||
   (a.signal.first??27)-(b.signal.first??27)||
   b.signal.need-a.signal.need||a.id.localeCompare(b.id))
 return {priority,screened:screened.length}
}

function signalPreview(){
 const {priority,screened}=signalCases()
 if(!screened||!priority.length)return ''
 const unread=priority.filter(c=>c.alert).length
 const count=unread?`<span class="sgNew">Hồ sơ có thay đổi · ${nfm(unread)}</span>`:''
 const total=S.page==='home'?`<span>Đã sàng lọc · ${nfm(screened)} / ${nfm(activeCases().length)}</span>`:''
 const more=priority.length>1?btn('signalBrowse',`Danh sách cảnh báo (${nfm(priority.length)})`,'ListChecks','lnk'):''
 return signalPanel(priority[0],count+total+more)
}

function signalEvent(s){
 if(s.kind==='baseline')return ''
 if(s.kind==='source'&&s.sourceChange){
   const x=s.sourceChange
   const label=x.kind==='income'?'Dự báo thu':'Dự báo chi'
   return `${label} · ${x.delta>0?'+':'−'}${esc(cash(Math.abs(x.delta)))} · Tuần ${esc(x.week)}`
 }
 if(s.kind==='source')return 'Dữ liệu tham chiếu đã thay đổi'+(s.previousNeed==null?' · Chưa có mốc đối chiếu':'')
 const incoming=(s.entryKind||s.kind)==='income'
 const label=s.kind==='undo'?(incoming?'Hoàn tác khoản thu':'Hoàn tác khoản chi'):
   (incoming?'Khoản thu mới':'Khoản chi mới')
 return `${label} · ${esc(cash(s.amount))} · Tuần ${esc(s.week)}`
}

function signalTiming(s){
 if(s.first)return `Tuần âm đầu · ${esc(s.first)} <span>Số tuần âm · ${esc(s.negative)}</span>`
 return s.need>0?'Số dư không âm nhưng thấp hơn đệm':'Dự báo không âm và đủ đệm'
}

function signalChange(s){
 if(s.previousNeed==null||s.delta==null)return ''
 if(s.delta===0)return 'Không đổi'
 const sign=s.delta>0?'+':'−'
 const pct=s.previousNeed>0?Math.abs(s.delta)/s.previousNeed*100:0
 const percent=pct>=.005?` (${sign}${nfm(pct,2)}%)`:''
 return sign+cash(Math.abs(s.delta))+percent
}

function signalAdvice(s){
 if(!s.need)return 'Đối chiếu lại lịch thu chi trước khi kết luận.'
 if(s.cat==='loss')return 'Kiểm tra biên gộp, chi phí và khả năng phục hồi trước khi cân nhắc vay.'
 if(s.kind==='expense'||s.kind==='income')return 'Xác minh chứng từ và ngày thanh toán của khoản vừa thêm.'
 if(!s.first)return 'Rà soát mức đệm và thời điểm các khoản chi lớn.'
 return 'Xác minh khoản thu nào có thể về trước hạn chi.'
}

function signalButton(c,ask){
 const action=ask?'signalAsk':'signalReview'
 return `<button type="button" class="btn${ask?'':' primary'}" data-a="${action}:${esc(c.id)}" data-rev="${esc(c.rev)}">${ic(ask?'MessageCircle':'ArrowRight',16)}${ask?'Soạn câu hỏi cho AI':'Xem hồ sơ'}</button>`
}

// The model selects the diagnostic and classifies its result. Only the local
// engine supplies numbers. Switching languages never triggers another request.
function reviewCopy(s,review,lang){
 const en=lang==='en',t=review.trial
 const amount=v=>Number(v).toLocaleString(en?'en-US':'vi-VN')+(en?' VND':' đ')
 const first=s.first,old=review.previousFirst,week=s.sourceChange?.week??s.week
 const finding=en?{
  pre_existing:`Cash was already negative in week ${first}, before the week ${week} entry.`,
  earlier:old?`The first negative week moved from week ${old} to week ${first}.`:`Cash now turns negative in week ${first}.`,
  later:`The first negative week moved back from week ${old} to week ${first}.`,
  buffer_only:'Cash stays non-negative but falls below the buffer.',
  closed:'The updated balances cover the buffer throughout the forecast.',
  same_start:`Cash still turns negative in week ${first}.`
 }:{
  pre_existing:`Dòng tiền đã âm từ tuần ${first}, trước phát sinh ở tuần ${week}.`,
  earlier:old?`Tuần âm đầu đến sớm hơn, từ tuần ${old} sang tuần ${first}.`:`Dòng tiền bắt đầu âm ở tuần ${first}.`,
  later:`Tuần âm đầu lùi từ tuần ${old} sang tuần ${first}.`,
  buffer_only:'Số dư không âm nhưng vẫn thấp hơn đệm.',
  closed:'Số dư mới đủ duy trì đệm trong toàn kỳ dự báo.',
  same_start:`Dòng tiền vẫn bắt đầu âm ở tuần ${first}.`
 }
 let assumption
 if(t.tool==='without_buffer'){
   assumption=en?'Diagnostic only, excluding the safety buffer':'Thử bỏ đệm để tách phần thiếu tiền thực tế'
 }else{
   const item=t.tool==='late_receipt'?(en?'the largest weekly inflow through the trough':'tổng thu của tuần thu nhiều nhất tính đến đáy'):
     s.entryKind==='income'?(en?'the new inflow':'khoản thu mới'):(en?'the new outflow':'khoản chi mới')
   assumption=en?`If ${item} (${amount(t.amount)}) moves from week ${t.fromWeek} to week ${t.toWeek} at no cost`:
     `Nếu dời ${item} (${amount(t.amount)}) từ tuần ${t.fromWeek} sang tuần ${t.toWeek} và không mất phí`
 }
 const verb=en?{lower:'falls to',higher:'rises to',unchanged:'stays at'}:{lower:'giảm còn',higher:'tăng lên',unchanged:'giữ ở mức'}
 const remaining=t.first?(en?`first negative in week ${t.first} · ${t.negative} negative ${t.negative===1?'week':'weeks'}`:`âm từ tuần ${t.first} · ${t.negative} tuần âm`):(en?'no negative weeks':'không có tuần âm')
 return `<div class="sgCopy" lang="${lang}" translate="no">
  <details class="sgTrial"><summary>
   <span class="sgFinding">${ic('Sparkles',16)}<span class="sgBy">${en?'AI review':'Nhận định AI'}</span> <strong>${esc(finding[review.timing])}</strong></span>
   <span class="sgToggle">${en?'View scenario':'Xem giả định'}${ic('ChevronDown',15)}</span>
  </summary>
   <p>${esc(assumption)}, ${en?'the projected need':'nhu cầu dự kiến'} ${esc(verb[review.effect])}
   <b>${esc(amount(t.need))}</b> · ${esc(remaining)}.</p>
  </details>
  <div class="sgQuestion"><b>${en?'Ask the customer':'Hỏi khách hàng'}</b> ${esc(review.questions[lang])}</div>
 </div>`
}

function reviewNote(s){
 const r=s.autoReview
 if(!r)return ''
 if(r.status==='ready')return reviewCopy(s,r,'vi')+reviewCopy(s,r,'en')
 const notice={pending:'AI đang kiểm tra giả định…',
   budget:'Đã hết lượt kiểm tra AI.',
   unavailable:'Chưa có nhận định AI đủ căn cứ.'}
 return ic(r.status==='pending'?'Sparkles':'Info',16)+'<span class="sgStatus">'+esc(notice[r.status]||notice.unavailable)+'</span>'
}

function updateReview(c){
 // A completed background check is not a new case revision. Do not re-render
 // the page, reset the RM's draft, close a dialog, or move keyboard focus.
 const node=document.querySelector('[data-sg-note]')
 if(!node||node.dataset.sgNote!==c.id||node.dataset.rev!==String(c.rev))return
 node.innerHTML=reviewNote(c.signal)
}

function signalPanel(c,summary=null){
 const s=c.signal,detail=summary===null,unread=detail?c.alert&&!c.alert.seen:c.alert
 const prior=s.previousNeed!=null&&s.delta!=null
 const metric=(title,v,cl='')=>`<div class="${cl}"><dt>${title}</dt><dd>${esc(v)}</dd></div>`
 const risk=!s.first&&s.need?'Hụt đệm':cats[s.cat][0]
 const reason=s.kind==='baseline'?risk:signalEvent(s)
 const timing=s.first?metric('Tuần âm đầu tiên',s.first,'sgFirst')+metric('Số tuần âm',s.negative+' / 26','sgCount'):''
 // The case workspace already shows the company above this panel.
 const subject=detail?'':`<div class="sgCase"><strong translate="no">${esc(c.name)}</strong><span>${esc(c.id)}</span><span class="sgReason">${reason}</span></div>`
 return `<section class="card sgPanel${unread?' sgChanged':''}" aria-labelledby="sgTitle">
  <div class="sgTop">
   <div class="sgHead"><h2 id="sgTitle">${ic('BellRing',18)}Cảnh báo dòng tiền</h2>${summary||''}</div>
   ${detail?`<span class="sgReason">${reason}</span>`:''}
   ${detail&&unread?btn('ack','Đánh dấu đã xem','Check','lnk sgAck'):''}
   ${subject}
   <dl class="sgMetrics">
    ${metric('Nhu cầu vốn gồm đệm',cash(s.need),'sgNeed')}
    ${prior?metric('Thay đổi nhu cầu',signalChange(s),s.delta>0?'sgIncrease':''):''}
    ${timing}
   </dl>
   ${timing?'':`<div class="sgBalance">${signalTiming(s)}</div>`}
   <div class="sgNote" role="status" aria-atomic="true" data-sg-note="${esc(c.id)}" data-rev="${esc(c.rev)}">${reviewNote(s)}</div>
  </div>
  ${s.autoReview?'':`<div class="sgAdvice">${signalAdvice(s)}</div>`}
  <div class="sgFoot">
   <details class="sgBasis">
    <summary>
     <span class="sgContext">Dự báo sơ bộ 26 tuần${s.asof?' · Ngày dữ liệu '+esc(fmtDate(s.asof)):''} · Chưa phải đề xuất vay.
      ${detail&&s.kind!=='baseline'?'<span class="sgExpired">Bản nháp và tư vấn cũ đã hết hiệu lực.</span>':''}
     </span>
     <span class="sgToggle">Xem căn cứ${ic('ChevronDown',15)}</span>
    </summary>
    <dl>${prior?metric('Trước thay đổi',cash(s.previousNeed)):''}
     ${metric('Thiếu trước đệm',cash(s.deficit))}${metric('Mức đệm',cash(s.buffer))}
    </dl>
    <p>Đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên đến triệu.</p>
   </details>
   <div class="sgActions">${signalButton(c,true)}${detail?'':signalButton(c,false)}</div>
  </div>
 </section>`
}

function signalList(page){
 const q=norm($('#signalSearch').value.trim())
 const rows=signalCases().priority.filter(c=>norm(c.id+' '+c.name).includes(q))
 const offset=(page-1)*6
 $('#signalMatches').innerHTML=rows.slice(offset,offset+6).map(c=>
   `<button class="choose" data-a="signalReview:${esc(c.id)}" data-rev="${esc(c.rev)}">${logo(c,true)}
    <span><b translate="no">${esc(c.name)} · ${esc(c.id)}</b>
    <small>${c.alert?'Dữ liệu đã thay đổi · ':''}${signalTiming(c.signal)}</small>
    <small>Nhu cầu gồm đệm · ${esc(cash(c.signal.need))}</small></span>${ic('ChevronRight',17)}</button>`
 ).join('')||'<p>Không tìm thấy doanh nghiệp phù hợp.</p>'
 $('#signalPages').innerHTML=(page>1?square('signalPage:'+(page-1),'ChevronLeft','Trang trước'):'')+
    `<span role="status">${rows.length?offset+1:0}–${Math.min(rows.length,offset+6)} / ${nfm(rows.length)}</span>`+
    (offset+6<rows.length?square('signalPage:'+(page+1),'ChevronRight','Trang sau'):'')
}

async function signalAction(action,id,el){
 if(isCustomer())return
 if(action==='signalBrowse'){
   show('Cảnh báo dòng tiền',`<p>Ưu tiên thay đổi chưa xem, sau đó đến tuần âm sớm hơn và nhu cầu lớn hơn.</p>
   <label class="search">${ic('Search',17)}<input id="signalSearch" type="search" aria-label="Tìm hồ sơ" placeholder="Mã SME hoặc tên minh họa"></label>
   <div id="signalMatches"></div>`, '<div id="signalPages"></div>')
   signalList(1)
   return $('#signalSearch').focus()
 }
 if(action==='signalPage'){
   signalList(Number(id))
   return $('#signalMatches button')?.focus()
 }
 const ask=action==='signalAsk'
 if(!ask&&action!=='signalReview')return
 loading=true
 try{
   const c=await openCase(id,ask?'chat':'lab')
   if(!ask||c!==S.c||isCustomer()||S.page!=='chat'||!c.consent)return
   // Opening rechecks scope, consent and revision. Do not insert stale or cross-case context.
   const field=$('#question')
   if(c.id!==id||String(c.rev)!==el.dataset.rev||!c.signal||!field||field.value)
     return toast('Hồ sơ đã thay đổi. Vui lòng mở lại.')
   field.value=language.text(c.signal.kind==='baseline'?
     'Giải thích dự báo dòng tiền và nhu cầu vốn. Tôi cần xác minh gì trước?':
     'Giải thích dự báo dòng tiền và nhu cầu vốn. Điều gì đã thay đổi, tôi cần xác minh gì trước?')
   field.focus()
 }finally{loading=false}
}
