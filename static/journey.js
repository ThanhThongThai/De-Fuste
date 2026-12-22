// Explicit, server-driven analysis. Each completed step has its own evidence.
const labSteps=[
 ['ChartSpline','Dự báo dòng tiền','Tính số dư 26 tuần','Đang tính lại dòng tiền'],
 ['ScanSearch','Đối chiếu hồ sơ','Kiểm tra điều kiện','Đang đối chiếu chứng từ và điều kiện sản phẩm'],
 ['Layers','Tổ hợp vốn','So sánh chi phí','Đang tính các tổ hợp vốn'],
 ['Sparkles','Thử rủi ro','So sánh hai giả định','Đang kiểm tra các giả định'],
 ['ShieldCheck','Kết quả & rủi ro','Tìm ngưỡng chịu đựng','Đang tìm ngưỡng và kịch bản nặng nhất']
]
const labClock=t=>new Date(t).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',second:'2-digit',day:'2-digit',month:'2-digit'})
const labCost=v=>v==null?'Chưa có':cash(v)
function labCompare(c){
 const rows=c.reviews||[]
 if(rows.length<2||!c.run)return ''
 const [a,b]=rows.slice(-2)
 const delta=(key,title,f=labCost)=>`<div><small>${title}</small><span>${f(a[key])} ${ic('ArrowRight',14)} <b>${f(b[key])}</b></span></div>`
 return `<section class="jCompare"><div><b>${ic('History',16)} So với lần trước</b><small>${esc(b.reason)}</small></div>
 ${delta('need','Nhu cầu sau đệm',v=>fm(v,4))}${delta('valid','Tổ hợp giữ đủ đệm',v=>v)}${delta('cost','Chi phí trực tiếp')}
 ${btn('labLog','Chi tiết','','lnk','ChevronRight')}</section>`
}
function labHistory(c,index){
 const rows=c.reviews||[],last=rows.at(-1)
 if(!last)return show('Lịch sử phân tích',note('Chưa có lượt hoàn tất. Kết quả sẽ được lưu sau bước kiểm tra rủi ro.'))
 const before=rows[index]||rows.at(-2)
 const pairs=[['need','Cần chuẩn bị'],['low','Đáy dự báo'],['negative','Tuần âm'],['valid','Tổ hợp đạt'],['debt','Vốn vay'],['face','Thu sớm'],['owner','Vốn chủ'],['shift','Giãn chi'],['cost','Chi phí trực tiếp'],['minimum','Đáy sau tổ hợp'],['risk','Hụt đệm lớn nhất khi thử rủi ro']]
 const val=(row,k)=>row?.[k]==null?'—':['valid','negative'].includes(k)?row[k]:cash(row[k])
 const line=(a,b,z,cl='')=>`<div class="jLine ${cl}"><span>${a}</span><span>${b}</span><strong>${z}</strong></div>`
 const table=line('Chỉ số',before?'Bản '+before.rev:'','Bản '+last.rev,'jLabels')+pairs.map(([k,l])=>line(l,val(before,k),val(last,k),before&&before[k]!==last[k]?'jHighlight':'')).join('')
 const detail=x=>`<b>Bản ${x.rev} · ${esc(x.reason)}</b><small>${labClock(x.when)} · ${x.valid}/${x.tested} tổ hợp đạt</small>`
 show('Các lần phân tích · '+esc(c.id),`<div class="jHistory"><div class="jLatest">${detail(last)}</div>${table}
 <p>Dấu — biểu thị chưa có kết quả phù hợp. Lưu tối đa 8 bản gần nhất. Số tiền theo từng giả định, chưa phải quyết định tín dụng.</p>
 ${rows.length>1?'<h3>Chọn bản để so sánh với lần cuối</h3>':''}
 ${rows.slice(0,-1).map((x,i)=>`<button data-a="labLog:${i}" class="${before===x?'chosen':''}"><span>${detail(x)}</span>${ic(before===x?'CircleCheck':'ChevronRight')}</button>`).reverse().join('')}</div>`,btn('history','Nhật ký thao tác','History')+(c.canRestore?btn('labRestore','Mở bản đã lưu','','btn primary'):btn('close','Đóng','','btn primary')))
}
function toolInsight(tool){
 if(!tool)return ''
 const title={forecast_collections:'Tập trung công nợ',forecast_operations:'Biên lợi nhuận',forecast_payments:'Áp lực thanh toán'}[tool.name]
 return reasoning((tool.mode==='GPT'?'AI chọn':tool.mode==='LOCAL'?'Công cụ tính toán':'Kết quả tính toán')+' · '+title,tool.text,'why')
}
function labStart(c){
 const input=(icon,label,value)=>`<div>${ic(icon,19)}<div><small>${label}</small><b>${value}</b></div></div>`
 const headline=c.canRestore?'Đã có bản phân tích còn hiệu lực':c.signal?'Phân tích phương án vốn':c.house?'Hộ kinh doanh cần<br>chuẩn bị bao nhiêu vốn?':'Doanh nghiệp cần<br>chuẩn bị bao nhiêu vốn?'
 const launch=(c.canRestore?btn('labRestore','Mở bản đã lưu','History','btn dfGo'):'')+
   btn('labAuto',c.canRestore?'Phân tích lại':c.run?'Suy luận lại':'Bắt đầu suy luận','Sparkles',c.canRestore?'btn dfStep':'btn dfGo')+
   btn('labStart','Chạy từng bước','ListChecks','btn dfStep')
 const guide=[['ChartSpline','Dự báo dòng tiền','Tìm tuần thiếu hụt và mức dự phòng'],['Layers','So sánh phương án vốn','Đối chiếu sản phẩm và chi phí'],['ShieldCheck','Kiểm tra rủi ro','Thử tình huống bất lợi trước khi đề xuất']]
 return `<section class="jIntro">
 <div class="jHero"><div><div class="jKicker">${ic('ShieldCheck',16)} Dữ liệu đầu vào · ${fmtDate(c.asof)}</div>
 <h2>${headline}</h2>
 <div class="dfLaunch">${launch}</div>
 <small class="dfNotice">${c.canRestore?'Mở bản đã lưu không gọi AI. ':''}${S.live?'Tối đa 3 lượt AI có phí.':'Tính trực tiếp từ hồ sơ.'} ${c.hasDraft?'Kết quả mới sẽ thay bản nháp.':''}</small>
 </div><div class="dfGuide">${guide.map(([icon,title,copy])=>`<div><i>${ic(icon,20)}</i><div><b>${title}</b><small>${copy}</small></div></div>`).join('')}</div></div>
 <div class="jSources">
 ${input('Wallet','Tiền sẵn có',cash(c.open))}
 ${input('CalendarRange','Lịch thu chi',c.weeks+' tuần')}
 ${input('Files','Phải thu',c.receivables+' khoản')}
 ${input('Landmark','Phải trả',c.payables+' khoản')}
 </div></section>
 <div class="dfShortcuts">${btn('labLimits','Giả định','SlidersHorizontal','lnk')}${btn('dataPanel','Cập nhật số liệu','RefreshCcw','lnk')}
 ${c.hasHistory?btn('labLog','Lịch sử phân tích','History','lnk'):''}
 ${S.live?btn('labOffline','Chỉ tính số liệu','Calculator','lnk'):''}</div>
 ${c.exchange.active?`<div class="jPending">Có trao đổi đang chờ xử lý. ${btn('exchange','Mở trao đổi','MessageCircle','lnk','ArrowRight')}</div>`:''}`
}
function labMetric(items){
 return `<div class="jMetrics">${items.map(([label,val])=>`<div><small>${label}</small><strong>${val}</strong></div>`).join('')}</div>`
}
function labHeading(title,sub){
 return `<h2>${title}</h2><p class="jSub">${sub}</p>`
}
function labCash(f){
 const low=f.low-1,top=Math.max(...f.cash,f.buffer,0),bot=Math.min(...f.cash,0)
 const y=v=>13+(top-v)*108/(top-bot||1),px=i=>14+i*23
 const pts=f.cash.map((v,i)=>px(i)+','+y(v)).join(' ')
 const title=f.first?'Thiếu tiền từ tuần '+f.first: f.need?'Số dư dương nhưng chưa đủ đệm':'Dự báo đủ tiền và đủ đệm'
 return labHeading(title,`${f.negative} tuần âm · Đáy ở tuần ${f.low} · ${f.back?'Số dư trở lại không âm ở tuần '+f.back:f.first?'Chưa phục hồi trong kỳ dự báo':'Theo số dư cuối tuần'}.`)
 +labMetric([['Thiếu hụt lớn nhất',cash(f.deficit)],['Đệm an toàn',cash(f.buffer)],['Cần chuẩn bị',cash(f.need)]])
 +toolInsight(f.diagnostic)
 +`<div class="jPlot"><div><b>Số dư cuối tuần</b><span><i></i> Số dư <i></i> Đệm</span></div>
 <svg viewBox="0 0 603 147" role="img" aria-label="Đường số dư cuối tuần, đánh dấu tuần thấp nhất">
 <defs><linearGradient id="jMint" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#42d29b" stop-opacity=".32"/><stop offset="1" stop-color="#70d9ba" stop-opacity=".04"/></linearGradient></defs>
 ${[13,49,85,121].map(n=>`<path d="M14 ${n}H589" stroke="#e3ece9"/>`).join('')}
 <polygon points="14,121 ${pts} 589,121" fill="url(#jMint)"/>
 <path d="M14 ${y(0)}H589" stroke="#a7bcb7"/><path d="M14 ${y(f.buffer)}H589" stroke="#b87920" stroke-dasharray="5 4" stroke-width="1.4"/>
 <polyline points="${pts}" fill="none" stroke="#007a61" stroke-width="2.5" stroke-linejoin="round"/>
 ${f.cash.map((v,i)=>`<circle cx="${px(i)}" cy="${y(v)}" r="${i===low?5:2.7}" fill="${v<0?'#df6b48':'#007a61'}"><title>T${i+1} · ${cash(v)}</title></circle>`).join('')}
 ${[1,6,11,16,21,26].map(v=>`<text x="${px(v-1)}" y="142" font-size="11" fill="#607b74" text-anchor="middle">T${v}</text>`).join('')}</svg></div>
 <div class="jMath"><label>Kiểm tra <select id="jWeek" aria-label="Tuần cần kiểm tra">${f.cash.map((x,j)=>`<option value="${j}" ${j===low?'selected':''}>Tuần ${j+1}</option>`).join('')}</select></label>
 <div id="jEq">${labEquation(f,low)}</div></div>
 <details class="jMore"><summary>Vì sao cần chuẩn bị ${cash(f.need)}?</summary>
 <p>Đệm bằng 14/30 chi phí vận hành tháng, làm tròn đến nghìn đồng và tối thiểu 30 triệu.</p>
 <p>Lấy đệm ${cash(f.buffer)} trừ số dư thấp nhất (${cash(f.minimum)}), lấy tối thiểu 0 rồi làm tròn lên triệu. Đây là nhu cầu vốn trước khi chọn nguồn bù.</p>
 ${btn('weeks','Đối chiếu bảng 26 tuần','BookOpen','lnk')}</details>`
}
function labEquation(f,j){
 return `<span>Đầu kỳ + Thu − Chi = Cuối kỳ</span><b>${cash(j?f.cash[j-1]:f.open)} + ${cash(f.flow[j])} − ${cash(f.expense[j])} = ${cash(f.cash[j])}</b>`
}

function labCheck(c,x){
 const ok=x.products.filter(p=>p.ok)
 const title=x.provided?'Có chứng từ mẫu cho khoản thu bổ sung':x.loss?'Chi phí vận hành vượt lãi gộp':!x.need?'Chưa có nhu cầu huy động vốn':x.conflict?'Hai nguồn công nợ chưa khớp':!x.source?.v?'Cần làm rõ nguồn trả nợ':'Đã tìm thấy khoản thu để đối chiếu'
 const text=x.provided?`Khoản thu ${cash(x.provided.amount)} ngày ${fmtDate(x.provided.date)}. Bước tiếp theo sẽ đối chiếu số tiền và hạn trả từng tổ hợp, không cộng khoản thu này lần nữa.`:x.loss?`Biên gộp ${pc(x.grossMargin)} so với chi phí vận hành ${pc(x.opexRatio)} doanh thu. Cần kiểm tra khả năng phục hồi trước khi xét vay.`:!x.need?'Đệm đã được bảo toàn. Chỉ theo dõi thay đổi của dòng tiền.':x.conflict?'Đối chiếu phạm vi và ngày chốt của các hóa đơn trước khi dùng làm nguồn trả.':x.source?.v?esc(x.source.label)+' · '+cash(x.source.v)+' dự kiến thu '+fmtDate(x.source.d)+'.':'Chưa xác định được hóa đơn hoặc đơn hàng đủ căn cứ để trả gốc và phí.'
 const facts=x.loss?[['Biên gộp',pc(x.grossMargin)],['Chi phí / doanh thu',pc(x.opexRatio)],['Tháng EBITDA âm',x.lossMonths]]:[['Công nợ đã xác nhận',cash(x.confirmed)],[x.count?'Tổng '+x.count+' hóa đơn xác nhận':'Hóa đơn đã xác nhận',cash(x.confirmedTotal)],['Qua điều kiện hồ sơ',ok.length+' / '+x.products.length]]
 const product=p=>`<div class="jProduct"><span class="${p.fit?'ok':''}">${ic(p.fit?'CircleCheck':'CircleAlert',17)}</span><div><b>${esc(p.bank)} · ${esc(p.code)}</b><p>${esc(p.issues.join(' · ')||'Đáp ứng điều kiện sơ bộ về số tiền và thời hạn')}</p></div><strong>${p.fit&&p.cost!=null?cash(p.cost):p.ok?'Cần đối chiếu':'Bị loại'}</strong></div>`
 const picks=x.products.slice(0,2)
 const vp=x.products.find(p=>p.bank==='VPBank')
 if(vp&&!picks.includes(vp)&&c.scope==='thi_truong')picks.push(vp)
 return labHeading(title,text)+labMetric(facts)
 +`<div class="jDivide"><b>${c.scope==='thi_truong'?'So sánh trong phạm vi thị trường':'Chỉ xét sản phẩm VPBank'}</b><small>Chi phí minh họa nếu phù hợp</small></div>
 ${picks.map(product).join('')}
 ${x.comparison?`<p class="jWarn">${emphasis(x.comparison)}</p>`:''}
 <details class="jMore"><summary>Xem điều kiện của cả ${x.products.length} sản phẩm</summary><p>Qua điều kiện hồ sơ chưa đủ để kết luận phù hợp. Cần xét trần vốn, ngày nhận, thời hạn và nguồn trả.</p>${x.products.map(product).join('')}</details>`
}
function labMix(c,x){
 const p=x.best,b=x.baseline,l=x.limits
 const loss=x.recovery
 const benefit=p&&b?b.total-p.total:0
 const title=x.loss?'Chưa nên vay để bù lỗ':!x.need?'Chưa cần huy động thêm':!p?'Chưa có tổ hợp giữ đủ đệm':benefit?'Có thể giảm '+fm(benefit,2)+' chi phí':p.debt?'Đã tìm thấy tổ hợp giữ đủ đệm':'Có thể bù thiếu hụt mà không vay'
 const rows=[['Chỉ dùng tín dụng',b?.debt?b.total:null],['Kết hợp các nguồn',p?.total]].filter(([k,v])=>v!=null)
 const mx=Math.max(1,...rows.map(r=>r[1]))
 return labHeading(title,p?formula(p):emphasis(x.decision))
 +labMetric([['Đã thử',x.tested+' tổ hợp'],['Không đạt',x.tested-x.valid],['Giữ được đệm',x.valid+' tổ hợp']])
 + (loss?`<div class="jNote"><b>Kiểm tra khả năng hòa vốn</b><p>${emphasis(loss.statement)}</p><p>${emphasis(loss.scenario)}</p></div>`:
 p?`<div class="jDivide"><b>Chi phí trực tiếp</b><small>Gồm lãi, phí và chiết khấu</small></div><div class="jBars">${rows.map(([k,v])=>`<div><span>${k}</span><i><i style="width:${100*v/mx}%"></i></i><strong>${cash(v)}</strong></div>`).join('')}</div>
 <p class="jWarn">${p.face?'Thu sớm '+cash(p.face)+' trừ '+cash(p.cut)+' chiết khấu. ':''}${p.shift?'Giả định giãn chi miễn phí '+p.days+' ngày. ':''}${p.unchecked?'Nguồn trả vẫn cần xác minh. ':''}Chưa tính chi phí cơ hội của vốn chủ.</p>`:
 `<div class="jNote"><b>Cần kiểm tra thêm</b><p>${esc(c.exchange.topics[0]?.question||'Kiểm tra lại lịch thu và chi.')}</p></div>`)
 +`${p?.debt&&x.rates?`<details class="jMore"><summary>Kiểm tra cách tính ${cash(p.total)} chi phí</summary>
 <p>Khoản ${esc(p.code)} từ ${fmtDate(p.draw)} tới ${fmtDate(p.repay)}. Trần khả dụng sau điều chỉnh là ${cash(p.cap)}.</p>
 <p>Lãi và phí = ${cash(p.debt)} × (${pc(x.rates.rate)} × ${x.rates.days}/365 + ${pc(x.rates.fee)}) ≈ ${cash(p.cost)}.</p>
 ${p.face?`<p>Chiết khấu = ${cash(p.face)} × ${nfm(l.discount/100)}% = ${cash(p.cut)}. Phần thu sớm được trừ khỏi dòng tiền tại hạn gốc.</p>`:''}
 <p>Tổng chi phí = ${cash(p.cost)} + ${cash(p.cut)} = ${cash(p.total)}. Sau khi hoàn trả, đáy số dư trong kỳ là ${cash(p.minimum)}.</p></details>`:''}
 <details class="jMore" ${!p&&!loss?'open':''}><summary>Giả định và lý do loại ${x.tested-x.valid} tổ hợp</summary>
 <p>Thử vốn chủ đến ${fm(l.owner*1e6)}, thu sớm đến ${fm(l.early*1e6)} với chiết khấu ${nfm(l.discount/100)}%, giãn tối đa ${l.defer} ngày nếu có thể. Ưu tiên chi phí thấp nhất trong các tổ hợp giữ đệm suốt kỳ.</p>
 ${Object.entries(x.denied).map(([k,n])=>`<div class="jWhy"><span>${esc(k)}</span><b>${n}</b></div>`).join('')}</details>`
}
function labPlan(c,x){
 const focus={recovery:'Phục hồi hoạt động',profit:'Hiệu quả kinh doanh',receivable_scope:'Phạm vi công nợ',timing:'Lịch thu và chi',repayment:'Nguồn trả nợ',paperwork:'Chứng từ',monitor:'Theo dõi biến động'}
 const heading=focus[x.focus]||'Rủi ro cần kiểm tra'
 return `<h2>${heading}</h2>${fallbackNote(x)}
 ${reasoning('Nhận định',x.lead||x.decision)}
 ${reasoning('Điểm cần kiểm tra',x.critique,'risk')}
 ${riskTrials(x.trials)}
 <div class="jDivide"><b>Tình huống chuẩn để đối chiếu ở bước 5</b></div>
 <div class="jTests">${x.tests.map((t,i)=>`<div><span>${i+1}</span><b>${esc(t.title)}</b>${x.selected.includes(t.kind)?'<small>Ưu tiên</small>':''}</div>`).join('')}</div>`
}
// Tickets and progress come from the server. Only the review time between requests is timed.
function labFact(row){
 const x=row.data
 switch(row.step){
 case 1:return (x.diagnostic?.mode==='GPT'?'AI chọn · ':'Tại máy · ')+({forecast_collections:'Công nợ',forecast_operations:'Biên lợi nhuận',forecast_payments:'Áp lực chi'}[x.diagnostic?.name]||'Dòng tiền')+' · '+(x.need?'Cần chuẩn bị '+fm(x.need):'Đủ đệm trong 26 tuần')
 case 2:return x.products.filter(p=>p.ok).length+'/'+x.products.length+' sản phẩm qua điều kiện hồ sơ'
 case 3:return x.valid+'/'+x.tested+' tổ hợp giữ được đệm'
 case 4:return x.trials?.length?'Đã so sánh hai giả định':x.tests.length+' tình huống cần kiểm tra'
 case 5:return x.boundaryCount?'Đã đối chiếu '+x.boundaryCount+' trường hợp cực đoan':x.riskCount+' phép thử đã thực hiện'
 }
}
// Hold the actual result, never a fabricated loading state. Stop/fast-forward can
// release this wait immediately. No later request (including paid step 4) starts early.
const labReadMs=2000
function labReadResult(j){
 j.reading=true
 render()
 return new Promise(resolve=>{
   const finish=()=>{
     clearTimeout(timer)
     j.release=null
     j.reading=false
     resolve()
   }
   const timer=setTimeout(finish,labReadMs)
   j.release=finish
 })
}
function labFast(){
 const j=S.journey
 if(!j?.busy||!j.paced||j.stopping)return
 j.paced=false
 if(j.release)j.release()
 else render()
}
function labProgress(j){
 const n=j.step-1,step=labSteps[n],stopping=j.stopping,done=j.reading&&!stopping
 const count=j.rows.length
 const description=[
 j.live?'AI đang chọn công cụ và kiểm tra dòng tiền.':'Cộng thu, trừ chi và xác định tuần thiếu vốn.',
 'Kiểm tra công nợ và phạm vi sản phẩm.',
 'So sánh vay, thu sớm, giãn chi và vốn chủ.',
 j.live?'AI chọn giả định, xem tác động rồi thử lại.':'Tính hai tình huống theo dòng tiền của hồ sơ.',
 'Đối chiếu mức dự phòng và nguồn trả nợ.'
 ][n]
 const title=stopping?'Đang dừng lượt này…':done?step[1]:n===0&&j.live?'Đang chọn công cụ phân tích':step[3]
 const fact=done?labFact(j.rows[n]):''
 return `<section class="dfProgress card ${done?'dfRead':''}" data-step="${j.step}" data-phase="${stopping?'stopping':done?'result':'working'}">
 <div class="dfProgressMain">
 <div class="dfHalo" aria-hidden="true"><div>${ic(done?step[0]:'Sparkles',32)}</div>${done?`<i>${ic('Check',16)}</i>`:''}</div>
 <div role="status" aria-atomic="true"><h2>${title}</h2><p>${stopping?'Đang xác nhận với máy chủ.':done?esc(fact):description}</p></div>
 <div class="dfTrack" role="progressbar" aria-label="Số bước đã hoàn thành" aria-valuemin="0" aria-valuemax="5" aria-valuenow="${count}">${labSteps.map((_,k)=>`<i class="${k<count?'past':k===n?'running':''}"></i>`).join('')}</div>
 <div class="dfRunMeta"><span>Bước ${j.step} / 5</span><span>${ic('Clock3',14)} <span data-elapsed>${elapsed(j.since)}</span></span></div>
 <div class="dfProgressActions">
 ${n<4&&!stopping?btn('labStop','Dừng suy luận','X','btn dfStop'):''}
 ${j.paced&&!stopping?btn('labFast','Xem nhanh','','lnk','ArrowRight'):''}
 </div>
 ${j.live&&(n===0||n===3)?'<small>Lượt AI đã gửi vẫn có thể tính phí.</small>':''}
 </div>
 <ol class="dfSteps">${labSteps.map(([icon,label],i)=>{
 const row=j.rows[i],current=i===n
 return `<li class="${row?'past':current?'running':''}" ${current?'aria-current="step"':''}><i>${row?ic('Check',16):current?'<span class="jSpin"></span>':i+1}</i><div><b>${label}</b>${row?`<span>${esc(labFact(row))}</span>`:''}</div></li>`
 }).join('')}</ol></section>`
}
function labPage(c){
 if(c.profileCheck?.locked)return profileLab(c)
 const j=S.journey?.id===c.id&&S.journey.rev===c.rev?S.journey:null
 if(j?.rows.length===5&&j.view===4&&c.run)return rmReport(c)
 if(!j){
   const err=S.labError?.id===c.id?S.labError:null
   const warning=err?`<div class="dfProblem" role="alert">${ic('CircleAlert',20)}<div><b>Chưa hoàn tất bước ${err.step} / 5</b><p>${esc(err.message)} ${err.billed?'Yêu cầu đã gửi có thể phát sinh phí. ':''}Hãy kiểm tra hồ sơ trước khi chạy lại.</p></div>${btn('refresh','Tải lại','RefreshCcw','btn')}</div>`:''
   return warning+intakeBridge(c)+alertStrip(c)+profileNotice(c)+`<div class="jHome">${labStart(c)}</div>`
 }
 if(j.busy)return labProgress(j)
 const n=j.rows.length,finished=n===5,view=j.view
 const next=labSteps[n]
 const actions=finished?btn('labReset','Lượt mới','ListRestart')+btn('ai','Xem kết quả chi tiết','','btn primary','ArrowRight'):btn('labFinish','Chạy đến cuối','','btn')+btn('labNext','Bước '+(n+1)+' · '+next[1],'','btn primary','ArrowRight')
 const rail=labSteps.map(([ico,label,sub],i)=>{
   const row=j.rows[i]
   return `<button data-a="labView:${i}" class="${view===i?'picked ':''}${row?'done':''}" ${row?'':'disabled'} ${view===i?'aria-current="step"':''}><i>${row?ic('Check',17):i+1}</i>
   <div><b>${label}</b><small>${sub}</small></div></button>`
 }).join('')
 const t=j.rows[view].data
 const content=`<div class="jStepTitle"><b>${ic(labSteps[view][0],17)} Bước 0${view+1} · ${labSteps[view][1]}</b></div>
 ${[()=>labCash(t),()=>labCheck(c,t),()=>labMix(c,t),()=>labPlan(c,t),()=>rmReport(c)][view]()}`
 return `<div class="jDesk"><div class="jControl"><div role="status"><b>${finished?'Hoàn tất suy luận':'Đã xong '+n+' / 5 bước'}</b>
 ${j.live&&n<4?'<small>Bước 4 dùng tối đa 2 lượt AI có phí.</small>':''}</div><div class="jActions">${actions}</div></div>
 <div class="jBoard"><aside class="jRail"><div class="jKicker">${ic('Waypoints',17)} Tiến trình</div>${rail}
 <div class="jRailFoot"> ${!finished?btn('labReset','Dừng và quay lại','ArrowLeft','lnk'):btn('labLog','So sánh các lần chạy','History','lnk')}</div></aside>
 <article class="jCard card">${content}</article></div>
 ${finished?labCompare(c):''}
 <div class="jHint">${ic('ShieldCheck',15)} Khách hàng chỉ nhận tư vấn sau khi chuyên viên duyệt và gửi.</div></div>`
}
function labStop(){
 const j=S.journey
 if(!j?.busy||j.stopping||j.step>=5)return
 j.stopping=true
 j.control?.abort()
 j.release?.()
 j.stopPending=post('analysis/cancel',{},AbortSignal.timeout(8000)).then(()=>true,()=>false)
 render()
}
async function beginRun(c,live,limits,auto){
 $('#toast').classList.remove('show')
 if(c.run){
   if(loading)return
   loading=true
   try{
     const next=await api('open',{id:c.id})
     if(next.rev!==c.rev||S.c!==c){await refresh();return toast('Hồ sơ đã thay đổi. Kiểm tra lại trước khi chạy.')}
     S.c=c=next;S.turns=[];S.sim=null
   }finally{loading=false}
 }
 S.labError=null
 S.journey={id:c.id,rev:c.rev,live,limits,rows:[],view:0,busy:true,ticket:null}
 S.page='lab'
 closePanel()
 document.body.classList.remove('menuopen')
 await labAdvance(c,auto)
}
async function labAdvance(c,auto=false){
 const j=S.journey
 if(!j||j.rev!==c.rev||j.id!==c.id||j.rows.length===5||loading)return
 loading=true
 j.paced=auto
 j.since=performance.now()
 j.busy=true
 scrollTo(0,0)
 const endClock=runClock(j.since)
 try{
   do{
     const step=j.rows.length+1
     j.step=step
     j.control=new AbortController()
     render()
     const signal=AbortSignal.any([j.control.signal,AbortSignal.timeout(j.live&&step===4?210000:j.live&&step===1?105000:42000)])
     const result=await post('analysis/step',{step,ticket:j.ticket,live:j.live,...(step===1&&j.limits?{limits:j.limits}:{})},signal)
     if(j.stopping)break
     if(S.journey!==j||S.c!==c||step!==result.step)throw Error('Hồ sơ đang xem đã thay đổi.')
     const {current,...row}=result
     j.rows.push(row)
     j.ticket=result.ticket
     j.view=step-1
     if(j.paced){
       await labReadResult(j)
       if(j.stopping||S.journey!==j||S.c!==c)break
     }
     if(current){
       S.c=current;j.rev=current.rev;S.turns=[];S.sim=null;S.scenario='base'
       j.busy=false
       S.page='ai'
       scrollTo(0,0)
       render()
       try{
         await connection()
         if(S.journey===j)cases=await api(groupPath('portfolio'))
       }catch(err){if(S.c)toast('Đã lưu kết quả. Hãy tải lại danh mục.')}
     }
   }while(auto&&j.rows.length<5)
 }catch(err){
   if(!j.stopping&&S.c?.id===c.id){
     S.journey=null
     S.labError={id:c.id,step:j.step,message:requestError(err),billed:j.live}
     if(!S.c?.consent||S.c.rev!==j.rev){S.labError=null;toast(requestError(err))}
   }
 }finally{
   endClock()
   if(j.stopping){
     const stopped=await j.stopPending
     if(S.journey===j)S.journey=null
     if(S.c?.id===c.id){
       if(stopped)toast('Đã dừng suy luận.')
       else S.labError={id:c.id,step:j.step,message:'Đã dừng tại máy. Chưa nhận được xác nhận từ máy chủ.',billed:j.live}
       if(j.live)await connection().catch(()=>{})
     }
   }
   j.busy=false;loading=false
   if(S.c)render()
 }
}
async function labAction(a,k,c){
 if(!c.consent||isCustomer())return
 if(a==='labLog'){
   const log=await api('analysis/history')
   if(S.c===c&&log.id===c.id&&log.rev===c.rev)labHistory({...c,reviews:log.reviews},k)
   return
 }
 if(a==='labRestore'){
   if(S.journey?.busy)return
   await mutate('analysis/restore',{})
   await go('ai')
   return
 }
 if(a==='labView'){if(+k===4&&c.run)return go('ai');S.journey.view=+k;render();return}
 if(a==='labReset'){
   if(S.journey?.rows.length<5)await post('analysis/cancel')
   S.journey=null;return openCase(c.id)
 }
 if(a==='labLimits'){
   return show('Giả định cho lượt mới',constraints(c,true),
   btn('labOffline','Chỉ tính số liệu','Calculator','btn '+(S.live?'':'primary'))+(S.live?btn('labAuto','Suy luận trực tuyến · Có phí','Sparkles','btn primary'):''))
 }
 if(['labStart','labOffline','labAuto'].includes(a)){
   const limits=getLimits()
   return beginRun(c,a!=='labOffline'&&!!S.live,limits,a!=='labStart')
 }
 if(a==='labNext'||a==='labFinish')await labAdvance(c,a==='labFinish')
}
document.addEventListener('change',ev=>{
 if(ev.target.id==='jWeek'&&S.journey&&$('#jEq'))$('#jEq').innerHTML=labEquation(S.journey.rows[0].data,+ev.target.value)
})
