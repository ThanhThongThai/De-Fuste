// RM-only screening. Never write screening figures into a case, analysis, draft or chat.
// Portfolio rows expose a saved need (including zero). An opened case may
// have that same run behind an explicit Restore action. Neither is an alert.
const radarStages={review:'Cần rà soát',watch:'Theo dõi',saved:'Đã phân tích',held:'Chưa sàng lọc'}
function radarStage(c){
 if(!c.signal||c.cat==='intake'||c.intake?.locked||c.unlinked||c.consent===false)return 'held'
 if(c.need!=null||c.canRestore||c.run)return 'saved'
 return c.alert||c.signal.kind!=='baseline'||c.signal.need>0?'review':'watch'
}
function radarOrder(a,b){
 return Number(!!b.alert)-Number(!!a.alert)||
   (a.signal.first??27)-(b.signal.first??27)||
   b.signal.need-a.signal.need||a.id.localeCompare(b.id)
}
function radarBucket(c){
 if(c.alert||c.signal.kind!=='baseline')return 'changed'
 if(!c.signal.first)return 'buffer'
 return c.signal.first===1?'first':'later'
}
const radarBuckets={all:'Tất cả',changed:'Có biến động',first:'Âm tuần 1',later:'Âm từ tuần 2 trở đi',buffer:'Chỉ hụt đệm'}
function radarFilters(stage){
 if(stage!=='review')return ''
 const totals={all:0,changed:0,first:0,later:0,buffer:0}
 for(const c of activeCases()){
   if(radarStage(c)!=='review')continue
   totals.all++
   totals[radarBucket(c)]++
 }
 return `<div class="sgFilter" role="group" aria-label="Lọc theo tín hiệu">${Object.entries(radarBuckets).map(([key,label])=>
   `<button data-a="signalBucket:${key}" aria-controls="tableBody" aria-pressed="${(S.bucket||'all')===key}">${label} <b>${nfm(totals[key])}</b></button>`).join('')}</div>`
}
function signalCases(){
 const counts={review:0,watch:0,saved:0,held:0},priority=[]
 for(const c of activeCases()){
   const stage=radarStage(c)
   counts[stage]++
   // Acknowledging only clears the unread notification. Work stays on Radar
   // until the RM has a current analysis. The service owns the separate inbox.
   if(stage==='review'&&(S.page==='home'||c.alert))priority.push(c)
 }
 return {priority:priority.sort(radarOrder),screened:activeCases().length-counts.held,counts}
}

function radarOverview(){
 const {counts,screened}=signalCases()
 return `<section class="sgOverview" aria-label="Sàng lọc dòng tiền">
  <div class="sgScope"><span>${ic('Radar',17)} Sàng lọc tự động · 26 tuần</span>
   <b>Đã sàng lọc · ${nfm(screened)} / ${nfm(activeCases().length)}</b>
   ${btn('signalGuide','Cách Radar hoạt động','CircleHelp','lnk')}
  </div>
  <div class="sgStages">${Object.entries(radarStages).map(([key,title])=>
   `<button type="button" data-a="signalStage:${key}" aria-pressed="${S.stage===key}" aria-controls="tableBody">
     <span>${title}</span><b>${nfm(counts[key])}</b>${ic('ChevronRight',15)}
   </button>`).join('')}
  </div>
 </section>`
}

function radarGuide(){
 show('Cách Radar hoạt động',
   item('1. Sàng lọc tự động','26 tuần','Hệ thống tính số dư từng tuần từ tiền sẵn có và lịch thu chi. Chỉ xét hồ sơ có quyền truy cập, đã đồng ý và đủ điều kiện. Bước này không gọi AI.')+
   item('2. Cần rà soát','Radar','Nhu cầu vốn dương hoặc dữ liệu mới đưa hồ sơ vào danh sách. Đánh dấu đã xem chỉ tắt thông báo. Hồ sơ đủ đệm, không có thay đổi sẽ ở nhóm Theo dõi.')+
   item('3. Kiểm tra biến động','AI','Khi được bật và còn lượt, AI có thể thử một giả định nếu nhu cầu thay đổi từ 100 triệu đồng, chuyển giữa 0 và có nhu cầu hoặc đổi tuần âm đầu tiên. Cần có mốc so sánh. Mở Radar không gọi AI.')+
   item('4. Phân tích đầy đủ','RM','RM kiểm tra dữ liệu và chạy phân tích. Chỉ kết quả đã lưu còn hiệu lực được tính vào tổng. Dữ liệu thay đổi sẽ làm mất hiệu lực kết quả và tư vấn cũ.')+
   note('RM duyệt nội dung trước khi gửi. Hệ thống không phê duyệt tín dụng.'))
}

function signalPreview(){
 const {priority,screened}=signalCases()
 if(!screened||!priority.length)return ''
 const unread=priority.filter(c=>c.alert).length
 const count=unread?`<span class="sgNew">Hồ sơ có thay đổi · ${nfm(unread)}</span>`:''
 const more=priority.length>1?btn('signalBrowse',`Danh sách cảnh báo (${nfm(priority.length)})`,'ListChecks','lnk'):''
 return signalPanel(priority[0],count+more)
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
 const seen=s.kind!=='baseline'&&!unread
 const timing=s.first?metric('Tuần âm đầu tiên',s.first,'sgFirst')+metric('Số tuần âm',s.negative+' / 26','sgCount'):''
 // The case workspace already shows the company above this panel.
 const subject=detail?'':`<div class="sgCase"><strong translate="no">${esc(c.name)}</strong><span>${esc(c.id)}</span><span class="sgReason">${reason}</span></div>`
 return `<section class="card sgPanel${unread?' sgChanged':''}" aria-labelledby="sgTitle">
  <div class="sgTop">
   <div class="sgHead"><h2 id="sgTitle">${ic('BellRing',18)}Cảnh báo dòng tiền</h2>${summary||''}
    ${seen?'<span class="sgSeen">Đã xem · Chờ phân tích</span>':''}</div>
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
    <p>Sàng lọc tự động từ tiền sẵn có và lịch thu chi. AI không tính các số liệu này.</p>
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
    <small>${c.alert?'Dữ liệu đã thay đổi · ':c.signal.kind!=='baseline'?'Đã xem · Chờ phân tích · ':''}${signalTiming(c.signal)}</small>
    <small>Nhu cầu gồm đệm · ${esc(cash(c.signal.need))}</small></span>${ic('ChevronRight',17)}</button>`
 ).join('')||'<p>Không tìm thấy doanh nghiệp phù hợp.</p>'
 $('#signalPages').innerHTML=(page>1?square('signalPage:'+(page-1),'ChevronLeft','Trang trước'):'')+
    `<span role="status">${rows.length?offset+1:0}–${Math.min(rows.length,offset+6)} / ${nfm(rows.length)}</span>`+
    (offset+6<rows.length?square('signalPage:'+(page+1),'ChevronRight','Trang sau'):'')
}

async function signalAction(action,id,el){
 if(isCustomer())return
 if(action==='signalGuide')return radarGuide()
 if(action==='signalStage'&&S.page==='home'&&Object.hasOwn(radarStages,id)){
   Object.assign(S,{stage:S.stage===id?null:id,bucket:'all',cat:'all',pg:1,q:'',sort:0})
   render()
   return $('[data-a="signalStage:'+id+'"]')?.focus()
 }
 if(action==='signalBucket'&&S.page==='home'&&S.stage==='review'&&Object.hasOwn(radarBuckets,id)){
   Object.assign(S,{bucket:id,pg:1})
   render()
   return $('[data-a="signalBucket:'+id+'"]')?.focus()
 }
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
