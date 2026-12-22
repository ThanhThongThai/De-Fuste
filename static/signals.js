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
 if(s.kind==='source')return s.previousNeed==null?'Chưa có mốc đối chiếu':''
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

function signalPanel(c,summary=null){
 const s=c.signal,detail=summary===null,unread=detail?c.alert&&!c.alert.seen:c.alert
 const prior=s.previousNeed!=null&&s.delta!=null
 const metric=(title,v,cl='')=>`<div class="${cl}"><dt>${title}</dt><dd>${esc(v)}</dd></div>`
 const risk=!s.first&&s.need?'Hụt đệm':cats[s.cat][0]
 const label=s.kind==='baseline'?risk:s.kind==='source'?'Dữ liệu tham chiếu đã thay đổi':'Dữ liệu đã thay đổi'
 const measured=s.asof?` · Ngày dữ liệu ${esc(fmtDate(s.asof))}`:''
 const event=signalEvent(s)
 return `<section class="card sgPanel${unread?' sgChanged':''}" aria-labelledby="sgTitle">
  <div class="sgHead"><h2 id="sgTitle">${ic('BellRing',18)}Cảnh báo dòng tiền</h2>${summary||''}
  ${detail&&unread?btn('ack','Đã xem','Check','lnk'):''}</div>
  <div class="sgBody">
   <div class="sgCase"><div><strong translate="no">${esc(c.name)}</strong> <span>${esc(c.id)}</span></div>
    <div class="sgReason"><b>${label}</b>${event?` <span>${event}</span>`:''}</div>
    <div class="sgWeeks">${signalTiming(s)}</div>
   </div>
   <dl>${prior?metric('Trước thay đổi',cash(s.previousNeed)):metric('Thiếu trước đệm',cash(s.deficit))}
    ${metric('Nhu cầu gồm đệm',cash(s.need),'sgNeed')}
    ${prior?metric('Mức thay đổi',signalChange(s),s.delta>0?'sgIncrease':''):metric('Mức đệm',cash(s.buffer))}
   </dl>
  </div>
  <div class="sgFoot">
   <div><strong>${signalAdvice(s)}</strong>
    <small>Dự báo 26 tuần${measured} · Số liệu sơ bộ, chưa phải đề xuất vay.</small>
    ${detail&&s.kind!=='baseline'?'<small>Bản nháp và tư vấn trước thay đổi đã hết hiệu lực.</small>':''}
   </div>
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
