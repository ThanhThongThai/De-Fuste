// RM summary. A run key scopes UI choices and unsent text to this opening only.
const reportDate=(iso,n=0)=>fmtDate(new Date(Date.parse(iso+'T00:00:00Z')+n*86400000).toISOString().slice(0,10))
const reportStart=(c,w)=>reportDate(c.asof,7*(w-1))
const reportPeriod=(c,w)=>reportStart(c,w).slice(0,5)+' – '+reportDate(c.asof,7*w-1).slice(0,5)
const reportMoney=n=>Math.abs(n)<1e6?cash(n):fm(n)
const reportFields=(key,v,style='')=>`<div><small>${key}</small><strong class="${style}">${v}</strong></div>`
function reportStory(c){
 const b=c.run.board,x=b.best,r=c.run
 const months=c.business?.months
 const age=months==null?'':months===0?'Mới bắt đầu':months%12===0?months/12+' năm':months+' tháng'
 const home=c.house?'Hộ kinh doanh':'Doanh nghiệp'
 const documented=c.intake?.status==='reviewed'?c.intake.facts?.purpose?.display:null
 const need=documented&&documented!=='Chưa rõ'?esc(documented)+' · Theo phiếu phỏng vấn.':
   !c.need?'Theo dõi lịch thu chi để giữ đủ dự phòng vận hành trong 26 tuần.':
   c.loss?'Cần xử lý thiếu hụt kéo dài và kiểm tra khả năng phục hồi hoạt động.':
   c.critical&&c.back?'Cần vốn để thanh toán cho nhà cung cấp trước khi dòng tiền hồi phục.':
   c.first?'Cần bù khoảng thiếu từ tuần '+c.first+' trong khi chờ tiền về.':'Cần bổ sung dự phòng vận hành.'
 const heading=c.loss?'Ưu tiên phục hồi hoạt động':!c.need?'Dòng tiền đang đủ dự phòng':
   !x?'Chưa có phương án giữ đủ dự phòng':x.debt&&x.unchecked?'Cần xác minh nguồn trả nợ':
   c.conflict?'Cần đối chiếu công nợ':!x.debt?'Có thể cân đối mà chưa cần vay':'Cần kiểm tra lịch thu trước khi vay'
 const due=c.date&&c.critical?'Khoản chi '+reportMoney(c.critical)+' đến hạn '+fmtDate(c.date)+'. ':''
 const first=due+(c.deficit?home+' dự kiến âm '+c.negative+' tuần, bắt đầu từ tuần '+c.first+'. Thiếu nhiều nhất '+reportMoney(c.deficit)+' vào cuối tuần '+c.low+'.':
   home+' có số dư thấp nhất '+reportMoney(c.minimum)+' vào tuần '+c.low+(c.need?', dưới mức dự phòng.':', đủ dự phòng cả kỳ.'))
 const unconfirmed=c.source?.ok===0
 const timely=x?.debt&&c.back?`Tuần ${c.back} dự kiến thu ${reportMoney(c.flow[c.back-1])}. Khoản vay giả định đến hạn ${fmtDate(x.repay)}. Cần xác minh tiền thực về trước hạn trả nợ.`:''
 const insight=c.loss?`Biên gộp ${pc(c.grossMargin)} so với chi phí vận hành ${pc(c.opexRatio)} doanh thu. Cần xác minh cách bù chi phí trước khi tính khoản vay mới.`:
  !c.need?'Theo dõi lại nếu phát sinh đơn hàng mới hoặc có thay đổi lịch thanh toán.':
  x?.face?`Phương án đang xét phụ thuộc vào việc thu sớm ${reportMoney(x.face)}. Cần kiểm tra bên mua có chấp nhận chiết khấu và ngày tiền về hay chưa.`:
  timely||(!x?.debt&&x?.shift?`Cần xác nhận được lùi hạn ${x.days} ngày miễn phí. Khoản chi vẫn phải thanh toán đủ vào ngày ${reportDate(c.date,x.days)}.`:r.decision||c.decision)
 const checks=[]
 if(x?.debt&&unconfirmed)checks.push(c.source.label+' chưa được xác nhận công nợ. Bên mua có thể xác nhận số tiền và ngày thanh toán không?')
 if(r.mode==='GPT'&&r.question)checks.push(r.question)
 if(c.loss)checks.push('Khoản chi nào có thể giảm và khi nào hoạt động trở lại hòa vốn?')
 if(x?.face)checks.push('Bên mua có đồng ý trả sớm '+reportMoney(x.face)+' và xác nhận mức chiết khấu không?')
 if(x?.debt&&x.unchecked)checks.push('Ai sẽ thanh toán, theo hợp đồng nào và tiền về trước '+fmtDate(x.repay)+' không?')
 if(x?.shift)checks.push('Nhà cung cấp có cho lùi hạn '+x.days+' ngày mà không thu phí không?')
 if(x?.owner)checks.push('Vốn tự có '+reportMoney(x.owner)+' có sẵn từ đầu kỳ và duy trì được bao lâu?')
 if(r.question&&!checks.includes(r.question))checks.push(r.question)
 if(!checks.length||checks.length<2&&c.need)checks.push(c.loss?'Có khoản phải thu nào có thể thu hồi ngay?':'Khoản chi nào bắt buộc đúng hạn và có nguồn bù nào khác?')
 const intro=c.back&&x?.debt?'Anh/chị cho em xin chứng từ và ngày dự kiến nhận tiền trong tuần '+reportPeriod(c,c.back)+'. Khoản nào có thể về trước ngày '+fmtDate(x.repay)+' ạ?':'Anh/chị giúp em xác nhận thêm thông tin này được không ạ?'
 const draft=[intro,...checks.slice(0,2).filter(q=>!(x?.debt&&c.back&&q.startsWith('Ai sẽ thanh toán')))].join('\n\n')
 return {heading,need,first,insight,age,checks:checks.slice(0,2),draft}
}
function reportIntro(c,s){
 const x=c.run.board.best,b=c.run.board,r=c.run,story=reportStory(c)
 const j=c.low-1,opening=j?c.cash[j-1]:c.open
 const saved=b.baseline&&x?b.baseline.total-x.total:0
 const status=c.exchange?.active?'Đang trao đổi':c.draft?statusText(c):c.need?'Chờ xác minh':'Theo dõi'
 const full=`<div class="df-long" id="dfLong" ${s.expand?'':'hidden'}>
 <h3>Căn cứ và điều kiện cần kiểm tra</h3>
 <p>Tuần ${j+1} bắt đầu với ${cash(opening)}. Sau khi thu ${cash(c.flow[j])} và chi ${cash(c.expense[j])}, số dư còn <b>${cash(c.cash[j])}</b>. Để giữ dự phòng ${cash(c.buffer)}, cần chuẩn bị <b>${cash(c.need)}</b> sau làm tròn.</p>
 ${x&&c.need?`<p>Phương án đang xét · <b>${formula(x)}</b>. Chi phí trực tiếp ${cash(x.total)}.${saved>0?' Có thể giảm <b>'+cash(saved)+'</b> so với chỉ vay nếu các điều kiện được xác nhận.':''}${x.shift?' Khoản chi được lùi tới '+reportDate(c.date,x.days)+' vẫn phải trả đủ.':''}</p>`:''}
 ${x?.debt?`<p>Cần đối chiếu thời điểm tiền về với ngày trả nợ <b>${fmtDate(x.repay)}</b>. Tổng thu của cả tuần chưa cho biết số tiền có sẵn tại ngày trả nợ.</p>`:''}
 ${[r.critique,r.decision,c.exchange.assessment?.source?.text].filter((v,i,arr)=>v&&v!==story.insight&&arr.indexOf(v)===i).map(v=>`<p>${emphasis(v)}</p>`).join('')}
 ${r.mode!=='GPT'?'<small>Nhận định dựa trên phép tính tại máy.</small>':''}
 ${r.diagnostic?.text?`<p>${emphasis(r.diagnostic.text)}</p>`:''}
 </div>`
 return `<header class="df-head">
 <div class="df-brand"><svg width="28" height="28" viewBox="0 0 32 32" aria-hidden="true"><rect width="32" height="32" rx="9" fill="var(--df-brand)"/><path d="M6 8H17a8 8 0 0 1 0 16H6m0-8h10" stroke="var(--df-lime)" fill="none" stroke-width="4"/></svg>De Fuste</div>
 <div class="df-identity"><b>${esc(c.name)}</b><small>${esc(c.id)} · ${c.scope==='thi_truong'?'Thị trường':'Chỉ VPBank'} · ${fmtDate(c.asof)}</small></div>
 <span class="df-status">${ic('Timer')}${esc(status)}</span>
 <div class="df-headTools">${btn('chat','Chat với AI','MessageCircle','df-talk')+square('workTools','Ellipsis','Công cụ hồ sơ')}</div>
 </header>
 <section class="df-context" aria-label="Hồ sơ và nhu cầu vốn">
 <div class="df-bio">${ic(c.house?'Store':'BriefcaseBusiness')}<b>${esc(c.industry)}</b>${story.age?`<span>${story.age} hoạt động</span>`:''}${c.business?`<span>${c.business.staff} nhân sự</span>`:''}</div>
 <div class="df-need"><b>Nhu cầu dự kiến</b><span>${story.need}</span></div></section>
 <div class="df-lead df-report"><div class="df-reading">
 <div class="df-overline">${ic('Sparkles')} Nhận định của De Fuste</div>
 <h2>${story.heading}</h2><p>${emphasis(story.first)}</p><p>${emphasis(story.insight)}</p>
 ${r.mode==='GPT'&&r.lead?`<p class="df-live">${emphasis(r.lead)}</p>`:''}
 <button type="button" class="df-link" data-a="reportExpand" aria-controls="dfLong" aria-expanded="${s.expand}">${s.expand?'Thu gọn phân tích':'Đọc phân tích đầy đủ'} ${ic('ChevronDown')}</button></div>
 <aside class="df-action"><h3>RM cần xác minh</h3>
 ${story.checks.map((q,i)=>`<div class="df-item"><span>${i+1}</span><div>${esc(q)}</div></div>`).join('')}
 <button type="button" class="df-main" data-a="reportDraft" aria-controls="dfDraft" aria-expanded="${s.editing}">${ic('MessageCircle')} Soạn câu hỏi</button></aside></div>
 ${full}
 <div class="df-draft" id="dfDraft" ${s.editing?'':'hidden'}>
 <div class="df-line"><h3>Bản nháp hỏi khách</h3>${btn('reportClose','Đóng','','df-link','X')}</div>
 <label>Nội dung để RM kiểm tra<textarea id="dfQuestionDraft" maxlength="1500" rows="4">${esc(s.draft??language.text(story.draft))}</textarea></label>
 <div class="df-line"><small>Bản nháp tạm trong phiên xem · Chưa gửi cho khách</small>${btn('reportCopy','Sao chép câu hỏi','ClipboardList','df-link')}</div>
 </div>`
}
function reportPlot(values,active=null){
 const high=Math.max(0,...values),low=Math.min(0,...values)
 const k=106/Math.max(1,high-low),axis=4+high*k
 return `<div class="df-plot" style="--axis:${axis}px" role="group" aria-label="Số dư cuối 26 tuần">${values.map((v,i)=>{
  const n=i+1,tag=active===null?'div':'button'
  const label='Tuần '+n+' · '+cash(v)
  const props=active===null?'class="df-bar" role="img"':`type="button" data-a="reportWeek:${n}" aria-pressed="${n===active}"`
  const style=`--h:${v?Math.max(1.4,Math.abs(v)*k):0}px;--pos:${axis-Math.max(0,v)*k}px;--tone:var(--df-${v<0?'down':'up'});--active:var(--df-${v<0?'red':'teal'})`
  return `<${tag} ${props} title="${label}" aria-label="${label}" style="${style}"><i></i>${[1,4,8,12,16,20,21,26].includes(n)||n===active?`<span>${n}</span>`:''}</${tag}>`
 }).join('')}</div>`
}
function reportForecast(c,s){
 const w=s.week,i=w-1,open=i?c.cash[i-1]:c.open
 const end=c.cash.findLastIndex(x=>x<0)+1
 const loss=c.negative?'Âm '+c.negative+' tuần'+(c.negative>1&&end-c.first+1===c.negative?', từ tuần '+c.first+' đến '+end:', bắt đầu từ tuần '+c.first):'Không có tuần âm'
 const nav=(delta,label)=>`<button type="button" data-a="reportMove:${delta}" aria-label="${label}" ${w+delta<1||w+delta>26?'disabled':''}>${ic(delta<0?'ChevronLeft':'ChevronRight')}</button>`
 return `<div class="df-kpis">
 ${reportFields('Thiếu theo dòng tiền',reportMoney(c.deficit),c.deficit?'df-red':'')}
 ${reportFields('Dự phòng vận hành',reportMoney(c.buffer))}
 ${reportFields('Cần chuẩn bị',reportMoney(c.need),'df-teal')}</div>
 <div class="df-line df-plotname"><b>Số dư cuối tuần <small>· đồng</small></b><span class="${c.negative?'df-red':'df-teal'}">${loss}</span></div>
 ${reportPlot(c.cash,w)}
 <div class="df-week"><div class="df-navigation">${nav(-1,'Tuần trước')}
 <div><b>Tuần ${w}</b><small>${reportPeriod(c,w)}</small></div>${nav(1,'Tuần sau')}</div>
 <div class="df-values" aria-live="polite">${reportFields('Đầu tuần',reportMoney(open))+reportFields('Thu',reportMoney(c.flow[i]))+reportFields('Chi',reportMoney(c.expense[i]))+reportFields('Cuối tuần',reportMoney(c.cash[i]),c.cash[i]<0?'df-red':'df-teal')}</div></div>
 <details data-math ${s.math?'open':''}><summary>Kiểm tra số liệu và giả định</summary><div class="df-details">
 <div>Tuần ${w} · ${cash(open)} + ${cash(c.flow[i])} − ${cash(c.expense[i])} = ${cash(c.cash[i])}</div>
 <p>Dự báo gốc chưa cộng khoản vay hoặc giãn chi. Tuần 1 bắt đầu ngày ${fmtDate(c.asof)} với ${cash(c.open)}. Đáy ở tuần ${c.low} là <b>${cash(c.minimum)}</b>.</p>
 <p>Đệm vận hành bằng 14 ngày chi phí theo tháng 30 ngày, tối thiểu 30 triệu đồng. Lấy đệm ${cash(c.buffer)} trừ số dư thấp nhất, chặn dưới ở 0 và làm tròn lên đến triệu. Cần chuẩn bị <b>${cash(c.need)}</b>.</p>
 <p>Phải thu ${cash(c.ar)}, phải trả ${cash(c.ap)}, dư nợ ${cash(c.debt)}, hạn mức còn lại ${cash(c.limit)} và chi phí vận hành ${cash(c.opex)} mỗi tháng.</p>
 <small>Nguồn · Lịch thu chi 26 tuần, công nợ và hồ sơ tham chiếu ${esc(c.id)}.</small></div></details>
 <div class="df-extra">${btn('detail','Mở dòng tiền chi tiết','ChartSpline','df-link')+btn('weeks','Bảng 26 tuần','CalendarDays','df-link')}</div>`
}
function reportOptions(c){
 const b=c.run.board,x=b.best
 const diff=b.baseline&&x?b.baseline.total-x.total:0
 const title=c.loss?'Ưu tiên giảm lỗ và phục hồi dòng tiền':!c.need?'Chưa cần bổ sung vốn':
   !x?'Chưa có phương án giữ đủ dự phòng':diff>0?'Có thể giảm '+reportMoney(diff)+' chi phí':!x.debt?'Có thể giữ dự phòng mà chưa cần vay':'Chi phí trong các phương án đã thử'
 const group=(label,hint,price,body,problem=false)=>`<details><summary><span>${label}<small>${hint}</small></span><b class="${problem?'df-red':''}">${price}</b></summary><p>${body}</p></details>`
 const loans=new Set()
 const rows=[]
 for(const v of [...b.ranked,b.baseline].filter(Boolean)){
   const p=c.products.find(z=>z.code===v.code)
   const plain=!(v.shift||v.face||v.owner)
   if(plain&&loans.has(v.code))continue
   if(plain)loans.add(v.code)
   const bank=esc(p?.bank||v.code||'')
   const label=[v.debt?(plain?'Chỉ vay ':'Vay ')+bank:'',v.face?'Thu sớm '+reportMoney(v.face):'',v.shift?'Giãn chi '+v.days+' ngày':'',v.owner?'Vốn chủ '+reportMoney(v.owner):''].filter(Boolean).join(' + ')||'Giữ lịch thu chi hiện tại'
   const hint=[v.debt?'Vay '+reportMoney(v.debt):'Không vay',v.unchecked?'Cần xác minh nguồn trả':'Đủ dự phòng trong mô phỏng'].join(' · ')
   const parts=[v.shift?'Lùi '+cash(v.shift)+' từ '+fmtDate(c.date)+' đến '+reportDate(c.date,v.days)+', giả định miễn phí.':'',
    v.face?'Thu sớm ngày '+fmtDate(v.earlyDate)+', chiết khấu '+cash(v.cut)+'.':'',
    v.owner?'Giữ vốn chủ trong suốt 26 tuần.':'',
    p?`${esc(p.product)} · ${esc(p.code)}. Nhận ngày ${fmtDate(v.draw)}, trả ngày ${fmtDate(v.repay)}. Lãi ${pc(p.rate)}/năm, phí ${pc(p.fee)}. Cần kiểm tra ${esc(p.proof)}.`:'',
    'Tổng chi phí '+cash(v.total)+'. Số dư thấp nhất '+cash(v.minimum)+', cao hơn dự phòng '+cash(v.minimum-c.buffer)+'.']
   rows.push(group(label,hint,reportMoney(v.total),parts.filter(Boolean).join(' ')))
 }
 if(!c.loss&&c.need){
   for(const p of c.products.filter(p=>p.fit&&p.reserve&&!loans.has(p.code)).slice(0,3)){
     rows.push(group('Chỉ vay '+esc(p.bank),'Vay '+reportMoney(p.amount)+' · '+esc(p.code),reportMoney(p.cost),
      `Dự kiến nhận ngày ${fmtDate(p.draw)}, dùng ${p.days} ngày đến ${fmtDate(p.repay)}. Lãi ${pc(p.rate)}/năm, phí ${pc(p.fee)}. ${esc(p.collateral)}. Cần kiểm tra ${esc(p.proof)}. ${p.reserve.gap?'Vẫn hụt đệm '+cash(p.reserve.gap)+'.':'Đáy sau khi trả nợ '+cash(p.reserve.minimum)+'.'}`,p.reserve.gap>0))
   }
   const move=b.deferOnly
   if(move&&move.need)rows.push(group('Chỉ lùi hạn, không vay','Giãn '+b.limits.defer+' ngày, giả định miễn phí',move.minimum<0?'Vẫn thiếu tiền':'Chưa đủ đệm',
     `${esc(move.description)} ${move.first&&move.first!==move.low?'Tuần '+move.first+' bắt đầu âm, với số dư '+cash(move.firstBalance)+'. ':''}Đáy tuần ${move.low} còn ${cash(move.minimum)}. Cần chuẩn bị thêm ${cash(move.need)} để giữ đệm.` ,true))
 }
 const rec=c.exchange?.assessment?.recovery
 const plain=c.products.filter(p=>p.fit&&p.reserve&&!p.reserve.gap).sort((a,z)=>a.cost-z.cost)
 const cheap=plain[0],fast=plain.find(p=>p.lag<cheap.lag&&p.bank!==cheap.bank&&p.amount===cheap.amount)
 const needsVpContext=c.scope==='thi_truong'&&c.comparison&&(!fast||fast.code!==c.vp?.code||c.vp?.reserve?.gap)
 const compare=fast&&!needsVpContext?`Với cùng số tiền vay, ${esc(fast.bank)} dự kiến nhanh hơn ${cheap.lag-fast.lag} ngày và tốn thêm <b>${cash(fast.cost-cheap.cost)}</b> so với ${esc(cheap.bank)}. Cần xác minh ngày nhận tiền trước khi chọn phương án.`:emphasis(c.comparison||'')
 return `<div class="df-line df-title"><h3>${title}</h3><small>${b.valid}/${b.tested} tổ hợp giữ đủ dự phòng</small></div>
 <div class="df-list">${rows.join('')}</div>
 ${rec?`<p class="df-note">${emphasis(rec.statement)}</p><p class="df-note"><b>${esc(rec.basis||'Giả định của bản nháp')}.</b> ${emphasis(rec.scenario)}</p><p class="df-sub">${esc(rec.method)}</p>${btn('recoveryChat','Thử mức giảm khác','MessageCircle','df-link')}`:''}
 ${compare&&c.need&&!c.loss?`<p class="df-note">${compare}</p>`:''}
 ${!x&&!rec?`<p class="df-note">${emphasis(c.decision)}</p>`:''}
 ${b.curve&&c.need?`<details><summary>So sánh số dư trước và sau phương án</summary>${forecastLines(c,b)}</details>`:''}
 <details><summary>Kiểm tra cách tính chi phí và lý do loại</summary>
 <p>Chi phí trực tiếp gồm chiết khấu và tiền vay nhân với tổng phí một lần và lãi năm quy đổi theo số ngày sử dụng trên 365. Chưa tính chi phí cơ hội của vốn chủ.</p>
 ${Object.entries(b.denied).map(([reason,n])=>`<p>${n} tổ hợp · ${esc(reason)}</p>`).join('')}</details>
 <div class="df-extra">${btn('plans','Xem điều kiện sản phẩm','Layers','df-link')+btn('labLimits','Đổi giả định','SlidersHorizontal','df-link')}</div>`
}
function reportScenarios(c){
 const b=c.run.board,s=b.stress
 const curve=b.curve||c.cash,minimum=Math.min(...curve)
 const scenarios=[{label:'Đúng kế hoạch',title:b.curve?'Giữ nguyên phương án đang xét':'Giữ nguyên dự báo gốc',
   cash:curve,minimum,negative:curve.filter(v=>v<0).length,week:curve.indexOf(minimum)+1,gap:Math.max(0,c.buffer-minimum)}]
 if(s){
   s.trials.forEach((r,i)=>scenarios.push({...r,label:(r.mode==='GPT'?'AI thử ':'Thử ')+(i+1)}))
   scenarios.push({...s.worst,label:'Nặng nhất đã thử',extreme:true})
 }
 const labels={due:'Không được lùi hạn',delay:'Thu trễ 2 tuần',short:'Chỉ thu 70%',refused:'Không thu sớm',drain:'Tăng chi 10%',late:'Vốn vay về trễ',owner:'Thiếu vốn chủ',recovery:'Hòa vốn'}
 for(const r of b.risks)scenarios.push({...r,label:labels[r.kind]||r.title})
 return scenarios
}
function reportRisk(c,s){
 const b=c.run.board,stress=b.stress,rows=reportScenarios(c)
 const r=rows[s.risk]||rows[0],low=r.minimum
 const code=r.kind||r.params?.failure
 const ask=r.extreme?'Xác minh các điều kiện có thể cùng thất bại và nguồn tiền dự phòng. Đây là giả định cực đoan, chưa có ước tính xác suất.':
   code==='due'?'Xin xác nhận hạn thanh toán mới và mọi khoản phí của nhà cung cấp.':
   code==='owner'?'Đối chiếu nguồn vốn tự có và thời điểm có thể sử dụng.':
   code==='late'?'Xác nhận ngày có thể nhận vốn và nguồn bù trước hạn thanh toán.':
   code==='drain'||c.loss?'Rà soát khoản chi có thể cắt giảm và khả năng thu hồi công nợ.':
   code==='refused'?'Xác nhận bên mua có chấp nhận trả sớm và mức chiết khấu dự kiến.':
   r.params?.week?'Xác minh ngày thực nhận khoản thu tuần '+r.params.week+' và nguồn thay thế nếu tiền về muộn.':
   b.best?.debt?'Đối chiếu bằng chứng thu tiền với ngày trả nợ '+fmtDate(b.best.repay)+'.':c.run.question
 const plan=b.best,product=plan&&c.products.find(p=>p.code===plan.code)
 const intro=plan&&c.need?'Giả định '+[plan.debt?'vay '+esc(product?.bank||plan.code)+' '+reportMoney(plan.debt):'không vay',plan.face?'thu sớm '+reportMoney(plan.face):'',plan.shift?'lùi hạn '+plan.days+' ngày':'',plan.owner?'bổ sung '+reportMoney(plan.owner)+' vốn chủ':''].filter(Boolean).join(', ')+'.':'Theo lịch thu chi gốc'
 const first=r.cash?.findIndex(n=>n<0)
 const net=low<0?`Âm <b>${r.negative} tuần</b>${first>=0?', bắt đầu từ tuần '+(first+1):''}. Thiếu nhiều nhất <b class="df-red">${cash(-low)}</b> ở tuần ${r.week}.`:
  `Số dư thấp nhất ở tuần ${r.week} còn <b class="df-teal">${cash(low)}</b>.`
 const back=r.fallback||(r.extreme?stress?.backup?.plan:null)
 return `<h3>${b.best?.debt?'Nếu kế hoạch thay đổi, doanh nghiệp có đủ tiền trả nợ?':'Doanh nghiệp còn giữ được dự phòng nếu thu chi thay đổi?'}</h3>
 <p class="df-sub">${intro}</p>
 <div class="df-scenarios" role="group" aria-label="Chọn tình huống">${rows.map((t,i)=>`<button type="button" data-a="reportRisk:${i}" aria-pressed="${s.risk===i}">${esc(t.label)}</button>`).join('')}</div>
 <div data-risk-result aria-live="polite"><p><b>${esc(r.title)}.</b> ${net}</p>
 <small>${r.gap?'Cần bù '+cash(r.gap)+' để giữ đủ dự phòng, đã gồm phần thiếu thực tế.':'Vẫn đủ dự phòng, còn dư '+cash(low-c.buffer)+'.'} ${esc(r.detail||'')} ${r.beyond?'Khoản thu về sau tuần 26.':''}</small></div>
 <div class="df-note df-risk-action"><b>Việc RM cần làm</b> ${esc(ask)}${back?`<p>Phương án dự phòng · ${formula(back)}. Chi phí ${cash(back.total)}.</p>`:''}</div>
 ${r.cash?`<details data-risk-curve ${s.showCurve?'open':''}><summary>Xem số dư 26 tuần trong tình huống này</summary>
 <div class="df-line df-plotname"><b>Số dư cuối tuần</b><small>Đáy tuần ${r.week} · ${cash(low)}</small></div>${reportPlot(r.cash)}</details>`:'<p class="df-sub">Bản lưu cũ chưa có biểu đồ này. Chạy lại để cập nhật.</p>'}
 ${stress?`<div class="df-bound"><b>Ngưỡng chịu đựng</b><p>${emphasis(stress.guidance)}</p><small>Thử riêng từng yếu tố theo tuần và từng 1%.</small></div>
 <details><summary>So sánh hai lần thử và xem cách tìm kịch bản nặng nhất</summary>
 ${riskTrials(stress.trials)}
 <p>Đã đối chiếu ${stress.checked} trường hợp ở biên cho từng tuần thu và các nhóm điều kiện vốn. Mỗi lần thay đổi khoản thu còn lại của một tuần, chậm tối đa ${stress.maxDelay} tuần, thu 0–100%, chi tăng tối đa ${stress.maxExpense}% mỗi tuần. Khi giữ nguyên tuần và điều kiện vốn, thu 0% và tăng chi tối đa cho số dư thấp nhất.</p>
 <p>${esc(stress.worst.title)}. Đáy ${cash(stress.worst.minimum)}. ${stress.worst.gap&&!stress.backup?'Chưa tìm được tổ hợp dự phòng đủ đệm và có nguồn trả xác định trong các phương án đã thử.':''}</p></details>`:''}
 ${b.joint?`<details><summary>Thử hai rủi ro chuẩn cùng lúc</summary><p>${esc(b.joint.title)}. Đáy tuần ${b.joint.week} còn <b>${cash(b.joint.minimum)}</b>. ${b.joint.gap?'Hụt đệm '+cash(b.joint.gap)+'.':'Vẫn đủ đệm.'}</p></details>`:''}`
}
const reportTabs={forecast:['Dự báo 26 tuần','ChartNoAxesCombined',reportForecast],options:['So sánh phương án','Scale',reportOptions],risk:['Thử rủi ro','ShieldAlert',reportRisk]}
function rmReport(c){
 if(!c.run?.board)return labStart(c)
 const b=c.run.board,r=c.run
 if(S.report?.key!==r.key)S.report={key:r.key,tab:'forecast',week:c.low,expand:false,editing:false,risk:b.stress?1+b.stress.priority:0}
 const s=S.report
 const history=S.journey?.rows?.length===5
 const exchange=c.exchange?.enabled&&(c.exchange.topics.length||c.exchange.thread.length)
 const draft=c.draft?btn('draft','Xem bản tư vấn','FileText','df-main'):
   btn(b.best&&c.need&&r.version==='vk-4.8'?'draftMix':'draft','Tạo nháp tư vấn','FileText','df-main')
 return `<div id="dfSummary" class="vkReview">
 <article class="df-shell">
 ${reportIntro(c,s)}
 <div class="df-evidence">
 <nav aria-label="Căn cứ của nhận định">${Object.entries(reportTabs).map(([id,[label,icon]])=>`<button type="button" data-a="reportTab:${id}" aria-pressed="${id===s.tab}" aria-controls="dfEvidence">${ic(icon)}${label}</button>`).join('')}</nav>
 <section id="dfEvidence" data-panel="${s.tab}">${reportTabs[s.tab][2](c,s)}</section></div>
 <div class="df-work jEnd">${btn('docs','Hồ sơ & chứng từ','FolderOpen','df-link')}
 ${c.intake?btn('intake','Phỏng vấn','MessageCircle','df-link'):''}
 ${exchange?btn('exchange',c.exchange.active?'Xem trao đổi':'Trao đổi hồ sơ','Inbox','df-link'):''}${draft}</div>
 <footer><span>${ic('ShieldCheck')}Đã có quyền phân tích</span><span>RM duyệt trước khi gửi · Chưa phê duyệt vay</span></footer>
 </article></div>
 <div class="dfShortcuts">${history?btn('reportSteps','Xem lại từng bước','ListChecks','lnk'):''}${btn('labReset','Lượt mới','ListRestart','lnk')+btn('labLimits','Giả định','SlidersHorizontal','lnk')+btn('dataPanel','Cập nhật số liệu','RefreshCcw','lnk')+btn('labLog','Lịch sử phân tích','History','lnk')}</div>`
}
document.addEventListener('input',ev=>{
 if(ev.target.id==='dfQuestionDraft'&&S.report)S.report.draft=ev.target.value
})
async function reportAction(a,k,c,el){
 const s=S.report
 if(!s||s.key!==c.run.key)return
 if(a==='reportSteps'&&S.journey){S.journey.view=0;return go('lab')}
 if(a==='reportExpand'){
   s.expand=!s.expand
   el.setAttribute('aria-expanded',String(s.expand))
   el.innerHTML=(s.expand?'Thu gọn phân tích':'Đọc phân tích đầy đủ')+' '+ic('ChevronDown')
   $('#dfLong').hidden=!s.expand
   return
 }
 if(a==='reportDraft'||a==='reportClose'){
   s.editing=a==='reportDraft'
   $('#dfDraft').hidden=!s.editing
   const button=$('[data-a="reportDraft"]')
   button.setAttribute('aria-expanded',String(s.editing))
   if(s.editing){$('#dfDraft').scrollIntoView({block:'nearest'});$('#dfQuestionDraft').focus({preventScroll:true})}
   else button.focus({preventScroll:true})
   return
 }
 if(a==='reportCopy'){
   const field=$('#dfQuestionDraft')
   try{await navigator.clipboard.writeText(field.value);toast('Đã sao chép câu hỏi')}
   catch{field.select();toast('Nội dung đã được chọn. Dùng lệnh sao chép của thiết bị.')}
   return
 }
 const panel=$('#dfEvidence')
 if(s.tab==='forecast')s.math=!!panel.querySelector('[data-math]')?.open
 if(s.tab==='risk')s.showCurve=!!panel.querySelector('[data-risk-curve]')?.open
 if(a==='reportTab'&&Object.hasOwn(reportTabs,k)){
   s.tab=k
   for(const button of $$('#dfSummary nav button'))button.setAttribute('aria-pressed',String(button===el))
 }else if(a==='reportWeek'||a==='reportMove'){
   s.week=Math.min(26,Math.max(1,a==='reportWeek'?+k:s.week+Number(k)))
 }else if(a==='reportRisk')s.risk=Number(k)
 else return
 panel.dataset.panel=s.tab
 panel.innerHTML=reportTabs[s.tab][2](c,s)
 if(a!=='reportTab'){
   const target=panel.querySelector('[data-a="'+el.dataset.a+'"]:enabled')||panel.querySelector('[aria-pressed=true]')
   target?.focus({preventScroll:true})
 }
}
