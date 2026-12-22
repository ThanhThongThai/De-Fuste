function cpField(label,name,val,type='number',more=''){
 return `<label>${esc(label)}<input name="${name}" type="${type}" value="${esc(String(val??''))}" ${type==='number'?'min="0" step="1"':''} ${more}></label>`
}
function cpPeriodError(input,message,focus){
 const error=input.form.querySelector('#cpPeriodsError')
 if(typeof language!=='undefined')message=language.text(message)
 input.setCustomValidity(message)
 input.setAttribute('aria-invalid',message?'true':'false')
 if(error.textContent!==message)error.textContent=message
 if(message&&focus){
   input.focus()
   input.closest('.cpPeriods').scrollIntoView({block:'nearest'})
 }
}
function cpCheckPeriods(input,focus=false){
 const n=input.valueAsNumber
 const valid=Number.isInteger(n)&&n>=Number(input.min)&&n<=Number(input.max)
 cpPeriodError(input,valid?'':'Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.',focus)
 return valid
}
function cpDebt(x={}){
 return `<div class="cpDebt">${cpField('Ngày trả','day',x.day,'date','required')}${cpField('Gốc cũ (đ)','principal',x.principal??0,'number','required')}${cpField('Lãi cũ (đ)','interest',x.interest??0,'number','required')}<label class="cpIncl"><input type="checkbox" name="included" ${x.included!==false?'checked':''}>Đã tính trong chi tuần</label>${square('cpRemove','X','Xóa kỳ')}</div>`
}
function cpSchedule(d){
 const t=d.terms,p=d.plans[0],options=d.products.filter(x=>x.ok&&x.cap&&x.draw<=d.due)
 return `<div class="cpSection">
 ${p?`<div class="cpLine"><h3>So phương án vốn</h3><small>Chưa phải đề nghị cho vay</small></div>
 <div class="cpCompare">${d.plans.map((x,k)=>`<button class="cpOption" data-a="cpPick:${k}" aria-pressed="${!k}"><span>${esc(x.label)}</span><b>${fm(x.amount)} · ${x.periods} kỳ</b><small>${esc(x.code)} · ${cpDate(x.repay)}</small><small>Chi phí ${cash(x.cost)}</small><small class="${x.bufferGap?'cpWarn':''}">Hụt đệm ${cash(x.bufferGap)}</small></button>`).join('')}</div>
 ${cpTable(['Ngày trả','Gốc','Lãi và phí','Cần trả','Bao phủ tháng*'],p.payments.map(x=>[cpDate(x.day),cash(x.principal),cash(x.interest+x.fee),cash(x.total),x.coverage==null?'—':cpNum(x.coverage)+' lần']))}
 <p>* Trung vị trước trả nợ ${cpMoney(d.available)} chia tổng nghĩa vụ đã khai trong tháng. ${d.debt&&!t.old.length?'Thiếu lịch nợ cũ, hệ số có thể cao hơn thực tế. ':''}Lịch giả định tính lãi theo dư nợ thực tế trên 365 ngày, phí ở kỳ đầu. Phải xác nhận phương thức trả và chi phí với ngân hàng.</p>
 ${cpTable(['Tháng đến hạn','Nợ cũ đã khai','Khoản vay mới','Cộng nghĩa vụ'],[...new Set([...p.payments,...t.old].map(x=>x.day.slice(0,7)))].sort().map(m=>{
   const old=t.old.reduce((s,x)=>s+(x.day.startsWith(m)?x.principal+x.interest:0),0),recent=p.payments.reduce((s,x)=>s+(x.day.startsWith(m)?x.total:0),0)
   return [m,d.debt&&!t.old.length?'Chưa khai':cash(old),cash(recent),cash(old+recent)]
 }))}
 ${cpStats([['Gốc, lãi và phí',cash(p.total)],['Sổ thu đến kỳ cuối',cash(p.receipts)],['Có cờ xác nhận',cash(p.confirmed)]])}`:`<p>${esc(d.headline)}. ${esc(d.warnings[0]||'')}</p>`}
 <form id="cpForm">
 <div class="cpLine"><h3>Đổi giả định</h3>${btn('cpReset','Về dữ liệu gốc','RefreshCcw','lnk')}</div>
 <div class="cpGrid">
 <label>Người đứng tên<select name="applicant">${[['record','Theo hồ sơ kinh doanh'],['personal_business','Cá nhân vay kinh doanh'],['living','Nhu cầu đời sống']].map(([k,v])=>`<option value="${k}" ${t.applicant===k?'selected':''}>${v}</option>`).join('')}</select></label>
 <label>Loại nhu cầu<select name="purpose">${[['working','Vốn lưu động'],['investment','Đầu tư'],['mixed','Có cả hai']].map(([k,v])=>`<option value="${k}" ${t.purpose===k?'selected':''}>${v}</option>`).join('')}</select></label>
 <label>Sản phẩm<select name="product"><option value="">Bộ lọc ban đầu</option>${options.map(x=>`<option value="${esc(x.code)}" ${(t.product||p?.code)===x.code?'selected':''}>${esc(x.code)}</option>`).join('')}</select></label>
 ${cpField('Số tiền rút (đ)','amount',t.amount||p?.amount)}
 ${cpField('Ngày rút','draw',t.draw||p?.draw,'date')}
 ${cpField('Ngày trả cuối','repay',t.repay||p?.repay,'date')}
 <div class="cpPeriods">
   <label for="cpPeriods">Số kỳ chia đều gốc</label>
   <input id="cpPeriods" name="periods" type="number" min="1" max="6" step="1" required
          value="${esc(String(t.periods))}" aria-describedby="cpPeriodsError">
   <span id="cpPeriodsError" role="alert" aria-atomic="true"></span>
 </div>
 ${cpField('Góp thêm đúng hạn (đ)','owner',t.owner)}
 ${cpField('Thu trước giờ chi (đ)','before',t.before)}
 ${cpField('Số tiền dời chi (đ)','deferral',t.deferral)}
 ${cpField('Hạn chi mới','later',t.later,'date')}
 ${cpField('Thu trễ (ngày)','delay',t.delay,'number','max="90" required')}
 ${cpField('Thiếu thu (%)','shock',t.shock,'number','max="100" required')}
 ${cpField('Chi bất thường (đ)','unexpected',t.unexpected)}
 ${cpField('Tuần phát sinh','unexpectedWeek',t.unexpectedWeek,'number','max="26" required')}
 ${cpField('Sinh hoạt mỗi tháng (đ)','household',t.household,'number','placeholder="Chưa xác định"')}
 </div>
 <p>Khoản thu trước giờ chi đã nằm trong thu tuần. Khoản dời phải thuộc công nợ ngày ${cpDate(d.due)}. Chi sinh hoạt chỉ điều chỉnh phần vượt số chủ đã rút trong hệ số tháng. Không tự cộng vào 26 tuần.</p>
 <div class="cpLine"><h3>Nợ cũ · ${cash(d.debt)}</h3>${btn('cpAdd','Thêm kỳ','Plus','lnk')}</div>
 <div id="cpDebts">${t.old.map(cpDebt).join('')}</div><p>Gộp theo ngày. Bỏ dấu chọn nếu khoản trả cũ chưa có trong chi tuần. Không trừ hai lần.</p>
 </form><div role="alert" class="cpError"></div>
 <div class="cpButtons">${btn('cpRun','Tính lại','Calculator','btn primary')}${p?btn('cpSave','Lưu giả định RM','FileCheck2','btn'):''}</div>
 <p>Chỉ lưu nội bộ cho phiên bản hồ sơ hiện tại. Không thay đổi hợp đồng, gửi cho khách hay chuyển thành bản tư vấn.</p></div>`
}
function cpRender(d,tab){
 const titles={overview:'Nhận định',schedule:'Lịch vay',history:'Giao dịch',evidence:'Bằng chứng'}
 show('Khả năng trả nợ',`<div class="cpRoot"><div class="cpLine"><strong>${esc(S.c.name)}</strong><small>${d.saved?'Đã lưu giả định RM':'Theo hồ sơ'} · ${esc(d.id)}</small></div>
 ${d.locked?cpInterview(d.intake):`<div class="cpNav">${Object.entries(titles).map(([k,name])=>`<button data-a="cpTab:${k}" aria-pressed="${tab===k}">${name}</button>`).join('')}</div>
 ${({overview:cpOverview,schedule:cpSchedule,history:cpTransactions,evidence:cpEvidence})[tab](d)}`}</div>`)
 const dlg=$('#overlay dialog')
 dlg.classList.add('cpDialog')
 dlg.assessment=d
 const form=$('#cpForm')
 if(!form)return
 const periods=form.elements.periods
 form.addEventListener('input',ev=>{
   form.dataset.edited='yes'
   if(ev.target===periods)cpCheckPeriods(periods)
 })
 periods.addEventListener('invalid',ev=>{
   ev.preventDefault()
   cpCheckPeriods(periods,true)
 })
 // Enter in a numeric field must not activate the first button (reset).
 form.addEventListener('keydown',ev=>{
   if(ev.key==='Enter'&&!ev.isComposing&&ev.target.type==='number'){
     ev.preventDefault()
     if(!ev.repeat)form.requestSubmit()
   }
 })
 form.addEventListener('click',ev=>{if(ev.target.closest('button'))ev.preventDefault()})
 form.addEventListener('submit',ev=>{
   ev.preventDefault()
   if(!loading)cpAction('cpRun','',form).catch(err=>toast(err.message))
 })
}
function cpValues(form){
 const out={}
 for(const input of form.querySelectorAll('.cpGrid [name]')){
    if(input.value!=='')out[input.name]=input.type==='number'?Number(input.value):input.value
 }
 out.old=[...form.querySelectorAll('.cpDebt')].map(row=>Object.fromEntries([...row.querySelectorAll('input')].map(x=>[x.name,x.type==='checkbox'?x.checked:x.type==='number'?Number(x.value):x.value])))
 return out
}
async function cpAction(a,k,el){
 const panel=$('#overlay dialog'),prev=panel?.assessment,form=$('#cpForm')
 if(a==='cpPick'&&form?.dataset.edited==='yes')return toast('Tính lại giả định trước khi đổi phương án.')
 if(a==='cpTab'){
   if(form&&form.dataset.edited==='yes')return toast('Bạn đã sửa giả định. Hãy tính lại hoặc chọn Về dữ liệu gốc.')
   return cpRender(prev,k)
 }
 if(a==='cpRemove'){form.dataset.edited='yes';return el.closest('.cpDebt').remove()}
 if(a==='cpAdd'){
    form.dataset.edited='yes'
    if($$('.cpDebt').length>=24)return toast('Tối đa 24 ngày trả.')
    $('#cpDebts').insertAdjacentHTML('beforeend',cpDebt())
    $('#cpDebts').lastElementChild.querySelector('input').focus()
    return
 }
 const context=S.c
 let body={intakeOnly:a==='cpIntake'},tab='overview'
 if(a==='cpRun'||a==='cpSave'){
    if(!cpCheckPeriods(form.elements.periods,true)||!form.reportValidity())return
    const values=cpValues(form)
    if(values.applicant==='living'&&a==='cpSave')return toast('Nhu cầu đời sống cần hồ sơ riêng.')
    body={terms:values.applicant==='living'?{applicant:'living'}:values,save:a==='cpSave'}
    tab='schedule'
 }else if(a==='cpReset'){body={terms:{}};tab='schedule'}
 else if(a==='cpPick'){
    const x=prev.plans[Number(k)]
    body={terms:{...prev.terms,product:x.code,amount:x.amount,draw:x.draw,repay:x.repay,periods:x.periods}}
    tab='schedule'
 }else if(a==='cpFromChat'){
    const x=S.turns[Number(k)]?.extra?.capacity
    if(x)body={terms:x.terms}
 }
 loading=true
 const button=el?.tagName==='BUTTON'?el:null
 if(button)button.disabled=true
 try{
    const data=await post('capacity',body,AbortSignal.timeout(30000))
    if(S.c!==context||data.id!==S.c.id)return
    S.c.rev=data.rev
    if(body.save){S.turns=[];render();toast('Đã lưu giả định cho RM')}
    if(panel&&!panel.open&&!body.save)return
    cpRender(data,tab)
 }catch(err){
    const msg=requestError(err)
    if(err.status===422&&err.field==='terms.periods'&&form){
      const input=form.elements.periods
      if(form.isConnected&&input.valueAsNumber===body.terms.periods)cpPeriodError(input,msg,true)
      return
    }
    if($('.cpError')){$('.cpError').textContent=msg;$('.cpError').scrollIntoView({block:'nearest'})}
    else toast(msg)
 }finally{loading=false;if(button)button.disabled=false}
}

const cpDate=fmtDate,cpNum=v=>nfm(v,2),cpMoney=v=>v==null?'Chưa rõ':cash(v)
function cpStats(pairs){
 return `<div class="cpStats">${pairs.map(([key,val])=>`<div><small>${esc(key)}</small><strong>${esc(String(val))}</strong></div>`).join('')}</div>`
}
function cpTable(labels,rows){
 return `<div class="cpScroll"><table class="cpTable"><thead><tr>${labels.map(l=>`<th>${esc(l)}</th>`).join('')}</tr></thead><tbody>${rows.map(r=>`<tr>${r.map(t=>`<td>${esc(String(t))}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
function cpNotes(list,title,style=''){
 return list?.length?`<section class="cpNotes ${style}"><strong>${esc(title)}</strong><ul>${list.map(x=>`<li>${emphasis(x)}</li>`).join('')}</ul></section>`:''
}
function cpProof(e){
 return e?`<div class="cpProof"><b>${esc(e.title)}</b><p>${esc(e.how)}</p><small>Có thể đối chiếu thêm với ${esc(e.alternative.toLocaleLowerCase('vi'))}.</small></div>`:''
}
function cpChecklist(i){
 const v=i.readiness
 return v?`<section class="cpCheck"><div class="cpLine"><b>${esc(v.phase)}</b><small>${v.known}/${v.total} mục đã có</small></div><progress value="${v.known}" max="${v.total}"></progress>
 ${v.pending.length?`<p>Cần làm rõ thêm về ${esc(v.pending.map(x=>x.label.toLowerCase()).join(', '))}.</p>`:''}
 ${v.flags.length?`<p class="cpWarn">${esc(v.flags[0])}</p>`:''}
 ${btn('cpIntake','Đối chiếu lời khai','FileText','lnk')}</section>`:''
}
function cpGuide(i){
 if(!i.readiness||i.status!=='ready')return ''
 const title={requested:'Đã tạm dừng',support:'Có thể bổ sung sau',verify:'Còn thông tin cần xác minh',complete:'Sẵn sàng để bạn xem lại'}[i.pauseReason]
 if(!title)return ''
 const v=i.readiness
 return `<div class="ivGuide"><b>${title}</b>${v.flags[0]?`<p>${esc(v.flags[0])}</p>`:''}${v.missing.length?`<p>Có thể bổ sung sau về ${esc(v.missing.slice(0,3).join(', ').toLowerCase())}.</p>`:''}Bạn vẫn có thể nhắn để sửa hoặc bổ sung. Chỉ khi bạn xác nhận, phiếu mới được gửi cho chuyên viên.<details><summary>Giấy tờ nào có thể hữu ích?</summary>${cpProof(v.evidence)}</details></div>`
}
function cpInterview(x){
 if(!x)return '<p>Chưa có lời khai để đối chiếu. Hãy chờ khách chia sẻ nhu cầu và nguồn trả.</p>'
 const v=x.readiness,s=x.statement
 return `<section class="cpSection"><h3>Thông tin đã hỏi · ${v.known}/${v.total} mục cốt lõi</h3><p>Chỉ dùng để trao đổi. Số dư và hạn mức chưa được ngân hàng xác minh.</p>
 ${cpStats([['Mức muốn vay (tùy chọn)',x.requested==null?'Chưa đề nghị':cpMoney(x.requested)],['Thiếu riêng đợt chi',cpMoney(x.need)],['Nghĩa vụ mỗi tháng',cpMoney(x.declaredDebt)],['Hạn chi',x.dueRelative?.display||cpDate(x.due)],['Dự thu',cpMoney(x.incoming)],['Ngày thu',x.paydayRelative?.display||cpDate(x.payday)]])}
 ${x.budget&&Object.keys(x.budget).length?cpStats([['Tổng dự toán',cpMoney(x.bill)],['Tích lũy',cpMoney(x.budget.savings)],['Để riêng',cpMoney(x.budget.reserve)],['Thực dùng',cpMoney(x.usable)],['Lương tháng',cpMoney(x.budget.salary)],['Sinh hoạt tháng',cpMoney(x.livingCosts)],['Dự tính trả nếu vay',cpMoney(x.budget.futurePayment)]]):''}
 ${x.equipmentCost!=null?cpStats([['Thiết bị dự tính mua riêng',cpMoney(x.equipmentCost)]]):''}
 ${x.revenue!=null||x.operatingCosts!=null?cpStats([[x.estimatedRevenue?'Doanh thu ước tính':'Doanh thu tháng',cpMoney(x.revenue)],['Chi kinh doanh',cpMoney(x.operatingCosts)],['Sau chi kinh doanh',cpMoney(x.operatingBalance)],['Sau các khoản đã khai',cpMoney(x.net)]]):''}
 ${x.transferSales!=null&&x.cashSales!=null?cpStats([['QR hoặc chuyển khoản',cpMoney(x.transferSales)],['Doanh thu tiền mặt',cpMoney(x.cashSales)]]):''}
 ${x.costsMissing?.length&&x.net!=null?'<p>Chưa tính '+x.costsMissing.map(esc).join(', ')+'.</p>':''}
 ${cpNotes(x.flags,'Điểm cần đối chiếu')}${cpNotes(v.pending.map(y=>y.label),'Thông tin còn thiếu','questions')}
 ${s?`<p>Sao kê có ${s.count} giao dịch từ ${cpDate(s.start)} đến ${cpDate(s.end)}. Chênh lệch thu chi ${cash(s.net)}. ${s.reconciled?'Khớp số dư theo tệp.':'Cần đối chiếu số dư.'}</p>`:''}
 ${cpProof(x.evidence)}</section>`
}
function cpPlot(d,p){
 const lo=Math.min(0,...d.baseCash,...p.cash),hi=Math.max(d.buffer,1,...d.baseCash,...p.cash)
 const y=v=>Math.round(114-(v-lo)*104/(hi-lo))
 const line=(a,color)=>`<polyline points="${a.map((x,j)=>[10+j*24,y(x)].join(',')).join(' ')}" stroke="${color}" stroke-width="2.6" stroke-linejoin="round" fill="none"/>`
 return `<div class="cpChart"><div class="cpLine"><b>Số dư cuối 26 tuần</b><small><i></i>Gốc　<i></i>Sau mô phỏng</small></div>
 <svg viewBox="0 0 620 142" role="img" aria-label="Số dư cuối tuần trước và sau mô phỏng"><line x1="10" x2="610" y1="${y(0)}" y2="${y(0)}" stroke="#be6333" stroke-dasharray="5 4"/>${line(d.baseCash,'#94aaa4')}${line(p.cash,'#00745d')}${[0,5,10,15,20,25].map(j=>`<text x="${10+j*24}" y="134" font-size="12" text-anchor="middle" fill="#52736c">T${j+1}</text>`).join('')}${p.cash.map((v,j)=>`<circle cx="${10+j*24}" cy="${y(v)}" r="3" fill="#00745d"><title>Tuần ${j+1} · ${cash(v)}</title></circle>`).join('')}</svg>
 <small>Đường đứt là mốc 0 đ. Thấp nhất ${cash(p.minimum)} ở tuần ${p.low}. Đệm mục tiêu ${cash(d.buffer)}.</small></div>`
}
function cpCompact(d,j){
 const p=d.plans[0]
 return `${cpStats([['Hạn chi',cpDate(d.due)],['Thiếu tại ngày chi',p?.dayGap==null?'Chưa tính':cash(p.dayGap)],['Chi phí lịch vay',p?cash(p.cost):'Chưa có lịch']])}${p?cpPlot(d,p):''}${btn('cpFromChat:'+j,'Xem và đổi lịch vay','Calculator','btn')}`
}
function cpOverview(d){
 const p=d.plans[0],r=p?.stress
 return `<div class="cpSection"><div class="cpHero"><small>${esc(d.identity)} · ${esc(d.industry)} · ${d.months} tháng hoạt động</small>
 <h2>${esc(d.headline)}</h2>
 <p>${p?`Thử rút <b>${cash(p.amount)}</b> ngày ${cpDate(p.draw)}, trả ${p.periods} kỳ đến ${cpDate(p.repay)}. Chi phí ước tính ${cash(p.cost)}. `:''}Đây là mô phỏng nội bộ, chưa phải quyết định cấp tín dụng.</p></div>
 ${cpStats([['Phải chi '+cpDate(d.due),cash(d.critical)],['Thiếu đúng ngày sau vay',p?.dayGap==null?'Chưa tính':cash(p.dayGap)],['Hụt đệm sau vay',p?cash(p.bufferGap):'Chưa có lịch']])}
 ${p?`<p>Số dư đầu tuần gốc ${cash(d.beforeWeek)}. Chỉ tính khoản đã xác định thu trước giờ chi, khoản rút và vốn bổ sung kịp hạn. Chưa biết thứ tự các khoản chi khác trong tuần.</p>${cpPlot(d,p)}`:''}
 ${p&&d.critical?`<details><summary>Đối chiếu phép tính ngày ${cpDate(d.due)}</summary>${cpTable(['Dòng tiền','Giá trị'],[['Đầu tuần gốc',cash(d.beforeWeek)],['Thu trước giờ chi',cash(d.terms.before)],['Tiền vay kịp hạn',cash(p.amount)],['Vốn góp thêm',cash(d.terms.owner)],['Chi tại hạn sau khi dời',cash(d.critical-d.terms.deferral)],['Dư sau chi và các kỳ nợ đã tính',cash(p.dayCash)]])}<p>Đã trừ nợ cũ và kỳ vay mới phải trả đến hết ngày chi theo giả định. Khoản nợ cũ thuộc các tuần trước chỉ được trừ thêm khi chưa nằm trong dự báo.</p></details>`:''}
 ${cpNotes(d.warnings.slice(0,3),'Vì sao cần kiểm tra')}
 ${cpNotes(d.questions,'Gợi ý hỏi khách','questions')}
 ${r?`<h3>Nếu vừa chậm vừa hụt thu</h3><p>Thử trên ${cash(r.base)} trong thu tuần ${r.week}. Nếu chậm ${r.late} ngày và thiếu ${r.cut}%${r.expense?`, đồng thời chi thêm ${cash(r.expense)} ở tuần ${r.expenseWeek}`:''}, có ${r.negative} tuần âm. Cần bù ${cash(r.bufferGap)} để giữ đệm.</p>${cpStats([['Đáy khi chậm',cash(r.minLate)],['Đáy khi hụt',cash(r.minLess)],['Kết hợp',cash(r.minimum)]])}`:''}
 ${d.warnings.length>3?`<details><summary>${d.warnings.length-3} lưu ý khác</summary>${cpNotes(d.warnings.slice(3),'Kiểm tra trước khi tư vấn')}</details>`:''}
 ${btn('cpTab:schedule','So lịch vay','Calculator','btn primary')}</div>`
}
function cpTransactions(d){
 const h=d.history
 return `<section class="cpSection"><h3>Tiền còn lại trước trả nợ</h3>
 <p>${h.count} giao dịch trong ${h.months} tháng có dữ liệu từ ${cpDate(h.start)} đến ${cpDate(h.end)}. Tách riêng ${h.partial.count} giao dịch của tháng chưa kết thúc.</p>
 ${cpStats([['Trung vị sau điều chỉnh',cpMoney(d.available)],['Số tháng âm',h.negative],['Tỷ trọng bên trả lớn nhất',h.concentration==null?'Chưa rõ':cpNum(h.concentration)+'%']])}
 ${cpTable(['Tháng','Thu khách hàng','Chi vận hành','Chủ rút','Còn lại','Lãi đã chi'],h.rows.map(m=>[m.month,...['sales','operations','owner','available','interest'].map(k=>m.count?cash(m[k]):'—')]))}
 <p>Còn lại bằng thu khách hàng trừ chi vận hành và chủ rút. Cột lãi để đối chiếu riêng. Trung vị điều chỉnh thêm phần sinh hoạt còn thiếu nếu có. Bỏ qua ${h.ignored} dòng khác. Chỉ phản ánh các giao dịch trong dữ liệu.</p></section>`
}
function cpEvidence(d){
 return `<div class="cpSection"><h3>${esc(d.rating.text)}</h3><p>${d.rating.status==='signed'?`Bản ký từ hệ thống ${esc(d.rating.model)} có hiệu lực đến ${new Date(d.rating.expires*1000).toLocaleDateString('vi-VN')}.`:'Không suy ra điểm tín dụng từ số mục khách trả lời.'}</p>
 ${cpStats([['Dư nợ hồ sơ',cash(d.debt)],['Ghi nhận quá hạn',d.overdue?'Có':'Không'],['Tài sản bảo đảm',cash(d.collateral)]])}
 ${d.cic!=null?`<p>Nhóm nợ CIC ghi trong bộ đề là ${esc(String(d.cic))}. Chưa có tra cứu trực tiếp.</p>`:''}
 ${cpTable(['Nội dung thẩm định','Tình trạng'],d.axes.map(x=>[x.label,x.value]))}
 ${d.products.length?`<details><summary>Đối chiếu ${d.products.length} sản phẩm</summary>${cpTable(['Mã','Kết quả ban đầu','Căn cứ'],d.products.map(x=>[x.code,x.ok?(x.fit?'Trong phạm vi':'Cần kiểm tra thêm'):'Không qua bộ lọc',x.reason||x.title]))}</details>`:''}
 ${cpNotes(d.missing,'Chứng từ cần rà soát')}
 ${cpProof(d.evidence)}
 ${d.intake?cpInterview(d.intake):''}
 <h3>Khoản phải thu trong 26 tuần</h3><p>Đối chiếu từng ngày với nguồn trả. Không cộng lần nữa vào dự báo.</p>
 ${d.ars.length?cpTable(['Ngày dự thu','Giá trị','Cờ xác nhận'],d.ars.map(x=>[cpDate(x.d),cash(x.v),x.ok?'Có':'Chưa có'])):'Chưa có khoản thu trong sổ.'}</div>`
}
