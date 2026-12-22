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
   if((stage==='review'&&S.page==='home')||(c.alert&&stage!=='held'))priority.push(c)
 }
 return {priority:priority.sort(radarOrder),screened:activeCases().length-counts.held,counts}
}

function radarOverview(){
 const {counts,screened}=signalCases()
 return `<section class="sgOverview" aria-label="Sàng lọc dòng tiền">
  <div class="sgScope"><span>${ic('Radar',17)} Sàng lọc tự động · 26 tuần</span>
   <b>Đã sàng lọc · ${nfm(screened)} / ${nfm(activeCases().length)}</b>
   ${btn('signalGuide','Cách Radar hoạt động','CircleHelp','lnk')}
   ${S.batchEnabled&&!isCustomer()?btn('signalBatch','Thử nhiều doanh nghiệp','Plus','btn primary'):''}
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
   item('3. Kiểm tra biến động','AI','Khi được bật và còn lượt, AI có thể so sánh các giả định nếu nhu cầu thay đổi từ 100 triệu đồng, chuyển giữa 0 và có nhu cầu hoặc đổi tuần âm đầu tiên. Cần có mốc so sánh. Mở Radar không gọi AI.')+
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

function batchLabel(s,lang){
 const en=lang==='en',undone=s.kind==='batch_undo'
 const label=en?(undone?'Reverted batch':'Batch update'):(undone?'Hoàn tác đợt':'Cập nhật theo đợt')
 const count=label+' · '+esc(s.batchCount)+(en?(s.batchCount===1?' entry':' entries'):' khoản')
 const changes=s.batchChanges||[]
 if(!changes.length)return count
 const x=changes.reduce((a,b)=>Math.abs(a.delta)>=Math.abs(b.delta)?a:b)
 const type=x.kind==='income'?(en?'Inflow':'Thu'):(en?'Outflow':'Chi')
 const value=en?Math.abs(x.delta).toLocaleString('en-US')+' VND':cash(Math.abs(x.delta))
 return count+' · '+type+(en?' W':' T')+esc(x.week)+' '+(x.delta>0?'+':'−')+esc(value)+
  (changes.length>1?(en?' (largest change)':' (biến động lớn nhất)'):'')
}

function signalEvent(s){
 if(s.kind==='baseline')return ''
 if(s.kind==='batch'||s.kind==='batch_undo'){
   return ['vi','en'].map(lang=>`<span class="sgBatchLabel" lang="${lang}" translate="no">${batchLabel(s,lang)}</span>`).join('')
 }
 if(s.kind==='source'){
   const x=s.sourceChange,bank=s.bankChange,parts=[]
   if(x){
     const label=x.kind==='income'?'Dự báo thu':'Dự báo chi'
     parts.push(`${label} · ${x.delta>0?'+':'−'}${esc(cash(Math.abs(x.delta)))} · Tuần ${esc(x.week)}`)
   }
   if(bank?.transactions)parts.push('Giao dịch ngân hàng thay đổi')
   if(bank?.accounts)parts.push('Dữ liệu tài khoản thay đổi')
   if(s.productChange)parts.push('Điều kiện sản phẩm thay đổi')
   return (parts.join(' · ')||'Dữ liệu tham chiếu đã thay đổi')+(s.previousNeed==null?' · Chưa có mốc đối chiếu':'')
 }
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
 if(s.batchCount&&!s.autoReview){
  if(s.kind==='batch_undo')return 'Đã hoàn tác số liệu. Không chạy lại AI.'
  if(Math.abs(s.delta)<100000000&&Boolean(s.previousNeed)===Boolean(s.need)&&s.first===s.previousFirst)
    return 'Chưa gọi AI vì mức thay đổi dưới 100 triệu đồng, tuần âm đầu và trạng thái thiếu vốn giữ nguyên.'
  return 'Chưa có kiểm tra AI cho đợt này.'
 }
 if(s.bankChange)return 'Đối chiếu giao dịch và số dư với dự báo trước khi điều chỉnh để tránh tính trùng.'
 if(s.productChange)return 'Kiểm tra lại điều kiện và chi phí sản phẩm trước khi tư vấn.'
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

// Observations and scenario results are server-calculated. The model selects
// the primary test, verifies the path and orders the questions for the RM.
function reviewInsights(s,r,lang,finding){
 const en=lang==='en',o=r.outlook
 const tr=(vi,english)=>en?english:vi
 const money=v=>Number(v).toLocaleString(en?'en-US':'vi-VN')+(en?' VND':' đ')
 const path={
  persistent:tr('Dự báo vẫn âm đến hết tuần 26.','Cash stays negative through week 26.'),
  recovered:tr(`Số dư dự kiến hết âm từ tuần ${o.back}.`,`Cash is projected to recover in week ${o.back}.`),
  repeated:tr(`Sau khi về mức không âm ở tuần ${o.back}, dòng tiền lại âm.`,`Cash turns negative again after recovering in week ${o.back}.`),
  late_onset:tr('Chưa đủ dữ liệu sau tuần 26 để đánh giá phục hồi.','Recovery beyond week 26 is unknown.'),
  clear:tr('Dự báo đủ tiền và đệm trong cả kỳ.','The forecast covers payments and the buffer throughout.'),
  buffer:tr('Dự báo hụt đệm nhưng vẫn đủ tiền chi.','Cash covers outflows but dips below the buffer.')
 }[r.path]
 const notes=[r.trial,...r.alternatives]
 const shift=notes.find(t=>t.tool==='shift_entry')
 const move=shift&&s.entryKind==='expense'&&s.need>0
 const implications={
  persistent:tr('Kiểm tra nguồn bù thiếu trước khi cân nhắc tài trợ.','Verify how the gap would be covered before considering funding.'),
  recovered:tr('Cần xác minh thời điểm tiền về.','Verify the timing of expected inflows.'),
  repeated:tr('Kiểm tra cả các kỳ sau lần phục hồi đầu tiên.','Check obligations after the first recovery.')
 }
 let implication=implications[r.path]||''
 if(move){
  const target=tr(`Nếu lùi riêng khoản chi mới đến tuần ${shift.toWeek} mà không mất phí, `,`Deferring only the new outflow to week ${shift.toWeek} at no cost `)
  implication=target+(shift.need<s.need?tr(`nhu cầu vốn gồm đệm giảm còn ${money(shift.need)}.`,`reduces the projected need including buffer to ${money(shift.need)}.`):
   shift.need===s.need?tr('nhu cầu vốn gồm đệm không giảm.','does not reduce the projected need including buffer.'):
   tr(`nhu cầu vốn gồm đệm tăng lên ${money(shift.need)}.`,`raises the projected need including buffer to ${money(shift.need)}.`))
 }
 const timing=['buffer','clear'].includes(r.path)?'':finding+' '
 const heading=tr('Nhận định AI','AI review')
 const checks={receipts:tr('Khoản thu','Receipts'),payments:tr('Khoản chi','Payments'),coverage:tr('Nguồn bù thiếu','Cash coverage')}
 const check=q=>`<li><strong>${checks[q.topic]}</strong> · ${esc(q[lang])}</li>`
 const drain=o.drainWeek?tr(`Từ đầu kỳ đến đáy dự báo, tuần ${o.drainWeek} có mức chi vượt thu lớn nhất (${money(o.drain)}).`,`Through the trough, the largest net outflow occurs in week ${o.drainWeek} (${money(o.drain)}).`):''
 const frequency=Number.isInteger(o.netOutWeeks)?tr(`Chi vượt thu trong ${o.netOutWeeks}/26 tuần.`,`Outflows exceed inflows in ${o.netOutWeeks} of 26 weeks.`):''
 const end=tr(`Số dư dự kiến cuối tuần 26 là ${money(o.closing)}.`,`Projected closing balance in week 26 is ${money(o.closing)}.`)
 const item=(t,n)=>{
  const labels={
   without_buffer:tr('Tách phần đệm để đối chiếu','Exclude buffer for diagnosis only'),
   late_receipt:tr('Thu muộn toàn bộ tiền của tuần','Delay all weekly inflows'),
   early_receipt:tr('Thu sớm toàn bộ tiền của tuần','Collect all weekly inflows early'),
   shift_entry:s.entryKind==='income'?tr('Lùi khoản thu mới','Delay the new inflow'):tr('Lùi khoản chi mới','Defer the new outflow')
  }
  const movement=t.tool==='without_buffer'?tr('Số làm tròn, giữ nguyên lịch','Rounded, same schedule'):
   `${money(t.amount)} · ${tr('Tuần','Week')} ${t.fromWeek} → ${t.toWeek}`
  const length=t.first?tr(`Âm từ tuần ${t.first} · ${t.negative} tuần âm`,`Negative from week ${t.first} · ${t.negative} negative ${t.negative===1?'week':'weeks'}`):tr('Không có tuần âm','No negative weeks')
  return `<li>
   <div><strong>${esc(labels[t.tool])}</strong>${n===0?'<span class="sgPrimary">'+tr('AI chọn','AI pick')+'</span>':''}<small>${esc(movement)}</small></div>
   <div><strong>${esc(money(t.need))}</strong><small>${esc(length)}</small></div>
  </li>`
 }
 return `<div class="sgCopy sgInsight" lang="${lang}" translate="no">
   <div class="sgFinding"><span class="sgBy">${ic('Sparkles',16)}${heading}</span> <strong>${esc(path)}</strong> ${esc(timing)}</div>
   ${implication?'<p class="sgImpact">'+esc(implication)+'</p>':''}
   <div class="sgNext"><b>${tr('Hỏi trước','Ask first')}</b> ${esc(r.checks[0][lang])}</div>
   <details class="sgTrial">
    <summary><span class="sgToggle">${tr('Căn cứ và giả định','Evidence and scenarios')} · ${notes.length}${ic('ChevronDown',15)}</span></summary>
    <div class="sgEvidence">${esc([frequency,drain,end].filter(Boolean).join(' '))}</div>
    <p>${tr('Mỗi phép thử dùng riêng lịch vừa cập nhật. Các khoản dời kỳ giữ nguyên số tiền và không mất phí. Cần xác minh với đối tác.','Each test starts from the updated schedule. Timing changes assume the full amount moves at no cost and require confirmation.')}</p>
    <div class="sgCompareTitle">${tr('Nhu cầu vốn theo từng giả định','Projected funding need by scenario')}</div>
    <ul class="sgCompare">${notes.map(item).join('')}</ul>
    <p>${tr('Tách đệm chỉ để đo phần thiếu tiền. Mô phỏng giữ nguyên lịch đã lưu và không phải quyết định tín dụng.','Removing the buffer isolates the cash gap. These tests do not change the schedule or approve credit.')}</p>
   </details>
   <details class="sgChecks"><summary><span class="sgToggle">${tr('Xác minh tiếp','Follow-up checks')} · 2${ic('ChevronDown',15)}</span></summary>
    <ol start="2">${r.checks.slice(1).map(check).join('')}</ol>
   </details>
 </div>`
}

// The model selects the diagnostic and classifies its result. Only the local
// engine supplies numbers. Switching languages never triggers another request.
function reviewCopy(s,review,lang){
 const en=lang==='en',t=review.trial
 const amount=v=>Number(v).toLocaleString(en?'en-US':'vi-VN')+(en?' VND':' đ')
 const first=s.first,old=review.previousFirst,week=s.sourceChange?.week??s.week
 const start=review.batchStartWeek
 const finding=en?{
  pre_existing:s.kind==='batch'?
   (start?`Cash first turns negative in week ${first}, before the first change in week ${start}.`:`Cash still turns negative in week ${first}.`):
   `Cash was already negative in week ${first}, before the week ${week} entry.`,
  earlier:old?`The first negative week moved from week ${old} to week ${first}.`:`Cash now turns negative in week ${first}.`,
  later:`The first negative week moved back from week ${old} to week ${first}.`,
  buffer_only:'Cash stays non-negative but falls below the buffer.',
  closed:'The updated balances cover the buffer throughout the forecast.',
  same_start:`Cash still turns negative in week ${first}.`
 }:{
  pre_existing:s.kind==='batch'?
   (start?`Dòng tiền đã âm từ tuần ${first}, trước thay đổi đầu tiên ở tuần ${start}.`:`Dòng tiền vẫn bắt đầu âm ở tuần ${first}.`):
   `Dòng tiền đã âm từ tuần ${first}, trước phát sinh ở tuần ${week}.`,
  earlier:old?`Tuần âm đầu đến sớm hơn, từ tuần ${old} sang tuần ${first}.`:`Dòng tiền bắt đầu âm ở tuần ${first}.`,
  later:`Tuần âm đầu lùi từ tuần ${old} sang tuần ${first}.`,
  buffer_only:'Số dư không âm nhưng vẫn thấp hơn đệm.',
  closed:'Số dư mới đủ duy trì đệm trong toàn kỳ dự báo.',
  same_start:`Dòng tiền vẫn bắt đầu âm ở tuần ${first}.`
 }
 // Keep older saved reviews intact. They have no additional evidence.
 if(review.outlook&&review.checks?.length===3&&Array.isArray(review.alternatives))
  return reviewInsights(s,review,lang,finding[review.timing])
 let assumption
 if(t.tool==='without_buffer'){
   assumption=en?'Diagnostic only, excluding the safety buffer':'Thử bỏ đệm để tách phần thiếu tiền thực tế'
 }else{
   const item=t.tool==='late_receipt'?(en?'the largest weekly inflow through the trough':'tổng thu của tuần thu nhiều nhất tính đến đáy'):
     s.sourceChange?(s.sourceChange.kind==='income'?(en?'the increase in forecast inflow':'phần tăng dự báo thu'):(en?'the increase in forecast outflow':'phần tăng dự báo chi')):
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

function reviewIssue(reason){
 const labels={
  timing:'Đã ẩn nhận định AI vì mốc thời gian không khớp dự báo.',
  effect:'Đã ẩn nhận định AI vì kết luận không khớp kết quả mô phỏng.',
  path:'Đã ẩn nhận định AI vì diễn biến dòng tiền không khớp dự báo.',
  questions:'Đã ẩn nhận định AI vì câu hỏi gợi ý chưa qua kiểm tra.',
  tool:'AI chưa chọn được phép thử hợp lệ.',
  format:'Đã ẩn nhận định AI vì phản hồi sai định dạng.',
  unknown:'Chưa có nhận định AI cho lần cập nhật này.'
 }
 return Object.hasOwn(labels,reason)?labels[reason]:labels.unknown
}

function reviewNote(s){
 const r=s.autoReview
 if(!r)return ''
 if(r.status==='ready')return reviewCopy(s,r,'vi')+reviewCopy(s,r,'en')
 const notice={pending:'AI đang kiểm tra giả định…',
   budget:'Đã hết lượt kiểm tra AI.',
   unavailable:reviewIssue(r.reason)}
 return ic(r.status==='pending'?'Sparkles':'Info',16)+'<span class="sgStatus">'+esc(notice[r.status]||notice.unavailable)+'</span>'
}

function updateReview(c){
 // A completed background check is not a new case revision. Do not re-render
 // the page, reset the RM's draft, close a dialog, or move keyboard focus.
 const node=document.querySelector('[data-sg-note]')
 if(!node||node.dataset.sgNote!==c.id||node.dataset.rev!==String(c.rev))return
 const signal=chatSignal(c)||c.signal
 node.innerHTML=reviewNote(signal)
 const trial=node.closest?.('.sgChat')?.querySelector('[data-a="signalTopic:trial"]')
 if(trial)trial.hidden=signal.autoReview?.status!=='ready'
}

function signalPanel(c,summary=null,chat=false){
 const s=c.signal,detail=summary===null,unread=detail?c.alert&&!c.alert.seen:c.alert
 const prior=s.previousNeed!=null&&s.delta!=null
 const metric=(title,v,cl='')=>`<div class="${cl}"><dt>${title}</dt><dd>${esc(v)}</dd></div>`
 const risk=!s.first&&s.need?'Hụt đệm':cats[s.cat][0]
 const reason=s.kind==='baseline'?risk:signalEvent(s)
 const saved=radarStage(c)==='saved'||!!c.radarContext,seen=s.kind!=='baseline'&&!unread&&!saved
 const guidance=c.hasHistory===false?'Cần phân tích trước khi tư vấn.':'Bản nháp và tư vấn cũ đã hết hiệu lực.'
 const timing=s.first?metric('Tuần âm đầu tiên',s.first,'sgFirst')+metric('Số tuần âm',s.negative+' / 26','sgCount'):''
 // The case workspace already shows the company above this panel.
 const subject=detail?'':`<div class="sgCase"><strong translate="no">${esc(c.name)}</strong><span>${esc(c.id)}</span><span class="sgReason">${reason}</span></div>`
 return `<section class="card sgPanel${unread?' sgChanged':''}${chat?' sgChat':''}" aria-labelledby="sgTitle">
  ${chat==='follow'?signalTopics(c):''}
  <div class="sgTop">
   <div class="sgHead"><h2 id="sgTitle">${ic('BellRing',18)}Cảnh báo dòng tiền</h2>${summary||''}
    ${seen?'<span class="sgSeen">Đã xem · Chờ phân tích</span>':saved?'<span class="sgStage saved">Đã phân tích</span>':''}</div>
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
  ${s.autoReview&&!s.bankChange&&!s.productChange?'':`<div class="sgAdvice">${signalAdvice(s)}</div>`}
  <div class="sgFoot">
   <details class="sgBasis">
    <summary>
     <span class="sgContext">Dự báo sơ bộ 26 tuần${s.asof?' · Ngày dữ liệu '+esc(fmtDate(s.asof)):''} · Chưa phải đề xuất vay.
      ${detail&&!saved&&s.kind!=='baseline'?'<span class="sgExpired">'+guidance+'</span>':''}
     </span>
     <span class="sgToggle">Xem căn cứ${ic('ChevronDown',15)}</span>
    </summary>
    <dl>${prior?metric('Trước thay đổi',cash(s.previousNeed)):''}
     ${metric('Thiếu trước đệm',cash(s.deficit))}${metric('Mức đệm',cash(s.buffer))}
    </dl>
    <p>Sàng lọc tự động từ tiền sẵn có và lịch thu chi. AI không tính các số liệu này.</p>
    <p>Đệm trừ số dư thấp nhất, tối thiểu bằng 0, làm tròn lên đến triệu.</p>
   </details>
   ${chat==='intro'?signalTopics(c):''}
   ${chat?'':`<div class="sgActions">${signalButton(c,true)}${detail?'':signalButton(c,false)}</div>`}
  </div>
 </section>`
}

// Only the server can supply the current event or the one retained for this
// analysis. Never infer a change from chat history or from a different profile.
function chatSignal(c){
 if(isCustomer()||!c.consent||!c.signal||c.unlinked||c.intake?.locked)return null
 if(c.signal.kind!=='baseline')return c.signal
 const saved=c.radarContext
 return saved&&saved.kind!=='baseline'&&saved.need===c.signal.need?saved:null
}

function signalConversation(c,compact){
 const s=chatSignal(c)
 if(!s)return ''
 const panel=signalPanel({...c,signal:s},null,compact?'follow':'intro')
 if(!compact)return `<div class="sgIntro">${panel}${c.canRestore?btn('labRestore','Mở phần phân tích đã lưu','History','dkText'):''}</div>`
 return `<details class="sgFollow" data-keep="radar">
  <summary>${ic('BellRing',16)}<span>Hỏi về cảnh báo</span><strong>${signalEvent(s)}</strong>${ic('ChevronDown',15)}</summary>
  ${panel}</details>`
}

function signalQuestions(s){
 const en=language.code==='en'
 const options={
   cause:['Điều gì thay đổi?',en?'What changed since the last forecast? Which entry affects funding need and the first negative week?':
     'Điều gì đã thay đổi so với trước? Khoản nào ảnh hưởng đến nhu cầu vốn và tuần âm đầu?']
 }
 const x=s.kind==='source'?s.sourceChange:['expense','income'].includes(s.kind)?{kind:s.kind,week:s.week,delta:s.amount}:null
 const incoming=x?.kind==='income'
 if(x&&['income','expense'].includes(x.kind)&&x.delta>0&&Number.isSafeInteger(x.delta)&&Number.isInteger(x.week)&&x.week>=1&&x.week<=24){
   const money=x.delta%1e6===0?(x.delta/1e6)+(en?' million VND':' triệu đồng'):
     x.delta.toLocaleString(en?'en-US':'vi-VN')+(en?' VND':' đồng')
   const kind=incoming?(en?'inflow':'thu'):(en?'outflow':'chi')
   const entry=s.kind==='source'?(en?`increase in forecast ${kind} of ${money}`:`phần tăng dự báo ${kind} ${money}`):
     (en?`new ${money} ${kind}`:`khoản ${kind} mới ${money}`)
   const question=en?`If only the ${entry} moves from week ${x.week} to week ${x.week+2} at no cost, how much funding is needed?`:
     `Nếu dời đúng ${entry} ở tuần ${x.week} sang tuần ${x.week+2} mà không mất phí, nhu cầu vốn còn bao nhiêu?`
   options.shift=[incoming?'Lùi khoản thu 2 tuần':'Lùi khoản chi 2 tuần',question]
 }
 if(!incoming&&s.first&&s.first+s.negative<=26)options.late=['Thu trễ 2 tuần',en?
   'If the receipt in the recovery week is delayed by 2 weeks, how much funding is needed?':
   'Nếu khoản thu của tuần phục hồi về muộn 2 tuần thì nhu cầu vốn thay đổi thế nào?']
 if(s.need>0)options.plans=['Có thể tránh vay?',en?'Could early collection or deferred payments avoid borrowing? Compare costs and risks.':
   'Có thể tránh vay bằng cách thu sớm hoặc giãn chi không? So sánh chi phí và rủi ro.']
 const check=s.bankChange?(en?'Which account balances and transactions must I reconcile before changing the forecast to avoid double counting?':
   'Tôi cần đối chiếu giao dịch và số dư nào trước khi điều chỉnh dự báo để tránh tính trùng?'):
   (en?'Which documents and payment dates should I verify before advising the customer?':
   'Tôi cần xác minh chứng từ và thời điểm thanh toán nào trước khi tư vấn?')
 options.verify=['Cần xác minh gì?',check]
 if(s.autoReview?.status==='ready')options.trial=['Giải thích giả định AI',en?
   'Explain the scenario tested in the Radar alert. How do funding need and the first negative week change?':
   'Giải thích giả định mà AI vừa thử trong cảnh báo Radar. Nhu cầu vốn và tuần âm đầu thay đổi thế nào?']
 return options
}

function signalTopics(c){
 const choices=signalQuestions(c.signal)
 if(c.signal.autoReview?.status==='pending')choices.trial=['Giải thích giả định AI',null]
 return `<div class="sgTopics" role="group" aria-label="Soạn câu hỏi cho AI">
  <b>${ic('MessageCircle',15)} Soạn câu hỏi cho AI</b>
  ${Object.entries(choices).map(([k,[label,question]])=>
   `<button type="button" data-a="signalTopic:${k}" data-case="${esc(c.id)}" data-rev="${esc(c.rev)}"${question?'':' hidden'}>${label}</button>`).join('')}
 </div>`
}

function seedQuestion(field,text){
 field.value=text
 field.radarDraft=text
 rememberQuestion(field)
 const follow=$('.sgFollow')
 if(follow)follow.open=false
 field.focus()
}

function signalTopic(topic,el,confirmed){
 const c=S.c,s=chatSignal(c),field=$('#question')
 if(!s||S.page!=='chat'||c.id!==el.dataset.case||String(c.rev)!==el.dataset.rev||!field||field.disabled)
   return toast('Hồ sơ đã thay đổi. Vui lòng mở lại.')
 const question=signalQuestions(s)[topic]?.[1]
 if(typeof question!=='string')return
 if(!confirmed&&field.value.trim()&&field.value!==field.radarDraft){
   return show('Thay câu đang soạn?',`<p translate="no">${esc(question)}</p>`,
    btn('close','Giữ câu đang soạn')+`<button class="btn primary" data-a="signalReplace:${esc(topic)}" data-case="${esc(c.id)}" data-rev="${esc(c.rev)}">Thay câu hỏi</button>`)
 }
 if(confirmed)closePanel()
 seedQuestion(field,question)
}

function signalInbox(){
 const count=cases.filter(c=>c.alert).length
 return `<button class="sgInbox" type="button" data-a="signalInbox" title="Cảnh báo chưa xem"${count?'':' hidden'}>
  ${ic('BellRing',17)}<span>Cảnh báo chưa xem</span><b>${nfm(count)}</b></button>`
}

function signalList(page){
 const q=norm($('#signalSearch').value.trim())
 const inbox=$('#signalSearch').dataset.inbox==='true'
 const rows=signalCases().priority.filter(c=>(!inbox||c.alert)&&norm(c.id+' '+c.name).includes(q))
 page=Math.max(1,Math.min(page,Math.ceil(rows.length/6)))
 $('#signalSearch').dataset.page=page
 const offset=(page-1)*6
 $('#signalMatches').innerHTML=rows.slice(offset,offset+6).map(c=>
   `<button class="choose" data-a="${inbox?'open':'signalReview'}:${esc(c.id)}" data-rev="${esc(c.rev)}">${logo(c,true)}
    <span><b translate="no">${esc(c.name)} · ${esc(c.id)}</b>
    <small>${c.alert?signalEvent(c.signal)+' · ':c.signal.kind!=='baseline'?'Đã xem · Chờ phân tích · ':''}${signalTiming(c.signal)}</small>
    <small>Nhu cầu gồm đệm · ${esc(cash(c.signal.need))}</small></span>${ic('ChevronRight',17)}</button>`
 ).join('')||'<p>Không tìm thấy doanh nghiệp phù hợp.</p>'
 $('#signalPages').innerHTML=(page>1?square('signalPage:'+(page-1),'ChevronLeft','Trang trước'):'')+
    `<span role="status">${rows.length?offset+1:0}–${Math.min(rows.length,offset+6)} / ${nfm(rows.length)}</span>`+
    (offset+6<rows.length?square('signalPage:'+(page+1),'ChevronRight','Trang sau'):'')
}

async function signalAction(action,id,el){
 if(isCustomer())return
 if(action==='signalTopic'||action==='signalReplace')return signalTopic(id,el,action==='signalReplace')
 if(action==='signalBatch'&&S.batchEnabled&&S.page==='home')return openRadarBatch()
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
 if(action==='signalBrowse'||action==='signalInbox'){
   const inbox=action==='signalInbox'
   show(inbox?'Cảnh báo chưa xem':'Cảnh báo dòng tiền',`<p>${inbox?'Chọn hồ sơ để hỏi AI về biến động.':'Ưu tiên thay đổi chưa xem, sau đó đến tuần âm sớm hơn và nhu cầu lớn hơn.'}</p>
   <label class="search">${ic('Search',17)}<input id="signalSearch" data-inbox="${inbox}" type="search" aria-label="Tìm hồ sơ" placeholder="Mã SME hoặc tên minh họa"></label>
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
   if(!ask||c!==S.c||isCustomer()||S.page!=='chat'||!c.consent||c.intake?.locked||c.profileCheck?.locked)return
   // Opening rechecks scope, consent and revision. Do not insert stale or cross-case context.
   const field=$('#question')
   if(c.id!==id||String(c.rev)!==el.dataset.rev||!c.signal||!field)
     return toast('Hồ sơ đã thay đổi. Vui lòng mở lại.')
   if(field.value)return field.focus()
   seedQuestion(field,language.text(c.signal.kind==='baseline'?
     'Giải thích dự báo dòng tiền và nhu cầu vốn. Tôi cần xác minh gì trước?':
     'Giải thích dự báo dòng tiền và nhu cầu vốn. Điều gì đã thay đổi, tôi cần xác minh gì trước?'))
 }finally{loading=false}
}
