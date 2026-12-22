// De Fuste · RM review and sandbox events
function alertStrip(c){
 if(isCustomer()||!c.consent||c.intake?.locked||c.unlinked)return ''
 const a=c.alert
 if((a&&!a.seen&&c.signal)||(c.pendingAnalysis&&radarStage(c)==='review'))return signalPanel(c)
 if(c.pendingAnalysis&&radarStage(c)==='watch')
   return `<div class="sgWatch">${ic('Radar',18)}<b>Theo dõi</b> Sàng lọc 26 tuần cho thấy số dư đủ đệm.</div>`
 if(!a||a.seen)return ''
 return `<section class="changeStrip"><div><b>${ic('RefreshCcw',16)} Dữ liệu đã thay đổi · ${esc(a.reason)}</b>
 <p>Hãy bắt đầu suy luận để kiểm tra số liệu mới. Bản nháp và tư vấn cũ đã hết hiệu lực.</p></div>
 ${btn('ack','Đã xem','Check')}</section>`
}
function radarChanges(){
 if(isCustomer())return ''
 const preview=signalPreview()
 if(preview)return preview
 const alerts=cases.filter(x=>x.alert)
 if(!alerts.length)return ''
 const a=alerts[0]
 return `<section class="changeStrip"><div><b>${ic('RefreshCcw',16)} ${alerts.length} hồ sơ có dữ liệu mới</b><p>${alerts.slice(0,4).map(x=>esc(x.id)).join('　 ')}${alerts.length>4?'…':''}</p></div>${btn('open:'+a.id,'Xem '+a.id,'','btn','ArrowRight')}</section>`
}
function dataPanel(c){
 const history=c.changes||[]
 show('Cập nhật số liệu',`<p>${c.id} · Sổ giả lập dùng chung cho RM và doanh nghiệp. Mọi thay đổi được lưu riêng, có thể hoàn tác từng lần.</p>
 <div class="vkInputs"><label>Phát sinh<select id="eventType"><option value="expense">Thêm khoản chi</option><option value="income">Thêm khoản thu</option></select></label>
 <label>Tuần áp dụng<select id="eventWeek">${Array.from({length:c.weeks},(_,j)=>`<option value="${j+1}" ${j+1===c.low?'selected':''}>T${j+1} · ${fmtDate(when(j+1))}</option>`).join('')}</select></label>
 <label class="wide">Số tiền · triệu đồng<input id="eventValue" type="number" value="500" min="1" max="100000" step="1" required></label></div>
 ${c.radarAI?note('Đang bật kiểm tra AI tự động. Biến động đáng chú ý có thể gửi số liệu đã lược bỏ định danh và phát sinh phí tối đa hai lượt gọi.'):''}
 ${note('Lưu dữ liệu để dùng cho lần suy luận tiếp theo. Bản nháp và tư vấn đang hiển thị sẽ hết hiệu lực.','amber')}
 ${history.length?'<h3 class="gapTop">Điều chỉnh gần nhất</h3>'+history.slice(-4).reverse().map(x=>item((x.kind==='expense'?'Chi':'Thu')+' tuần '+x.week,cash(x.amount*1e6))).join(''):''}`,
 (history.length?btn('undoEvent','Hoàn tác lần cuối','RefreshCcw'):'')+btn('applyEvent','Lưu dữ liệu','RefreshCcw','btn primary'))
}
function constraints(c,inputsOnly=false){
 const l=c.exchange.limits
 const locked=c.exchange.locked
 const input=(id,title,value,max,step=1)=>`<label>${title}<input id="opt${id}" ${locked.includes(id.toLowerCase())?'disabled':''} type="number"  min="0" max="${max}" step="${step}" value="${value}" required></label>`
 return `<section class="card pad limitCard">${inputsOnly?'':`<h2>Giả định tính toán</h2>`}
 <div class="vkInputs">${input('Owner','Vốn chủ · triệu',l.owner,100000)}${input('Defer','Giãn chi · ngày',l.defer,90)}
 ${input('Early','Thu sớm · triệu',l.early,100000)}${input('Discount','Chiết khấu · %',l.discount/100,3,.01)}</div>
 <p class="small muted">${locked.length?'Các ô khóa theo phản hồi đã kiểm tra. Để thay đổi, hãy hỏi lại khách. ':''}Nhập trần từng nguồn. Đặt 0 để bỏ qua. Giả định vốn chủ giữ đủ 26 tuần và nhà cung cấp miễn phí giãn chi.</p>
 ${inputsOnly?'':`${S.live?btn('review','Phân tích trực tuyến · Có phí','Sparkles','btn primary full'):''}
 ${btn('calcLocal','Tính lại số liệu','Calculator','btn full '+(S.live?'':'primary'))}`}
 ${c.draft?'<p class="small muted">Kết quả mới sẽ thay thế bản nháp hiện tại.</p>':''}</section>`

}
function getLimits(){
 if(!$('#optOwner'))return null
 const values={}
 for(const id of ['Owner','Defer','Early','Discount']){
  const n=$('#opt'+id)
  if(!n.reportValidity())throw Error('Hãy kiểm tra lại các giả định.')
  values[id.toLowerCase()]=Math.round(+n.value*(id==='Discount'?100:1))
 }
 return values
}
function formula(x){
 if(!x)return 'Chưa có phương án giữ đủ đệm'
 return [x.owner?'Vốn chủ '+fm(x.owner):'',x.shift?'Giãn chi '+x.days+' ngày':'',x.face?'Thu sớm '+fm(x.face):'',x.debt?esc(x.code)+' · '+fm(x.debt):'Không vay'].filter(Boolean).join(' + ')
}
function forecastLines(c,b){
 const a=c.cash,z=b.curve
 if(!z)return ''
 const hi=Math.max(...a,...z,c.buffer),lo=Math.min(...a,...z,0)
 const y=v=>12+(hi-v)/Math.max(hi-lo,1)*106
 const line=arr=>arr.map((v,j)=>`${j*24+8},${y(v)}`).join(' ')
 return `<div class="trendMix"><div><span>Dự báo hiện tại</span><span>Sau tổ hợp</span><span>Đệm ${fm(c.buffer)}</span></div>
 <svg viewBox="0 0 616 132" preserveAspectRatio="none" role="img" aria-label="Số dư cuối tuần trước và sau tổ hợp">
 ${[12,47,82,118].map(h=>`<path d="M8 ${h}H608" stroke="#e5efec"/>`).join('')}
 <path d="M8 ${y(c.buffer)}H608" stroke="#c1802c" stroke-width="1.5" stroke-dasharray="4 4"/>
 <polyline points="${line(a)}" stroke="#90a6a1" stroke-width="2" fill="none" />
 <polyline points="${line(z)}" stroke="#008561" stroke-width="3" stroke-linejoin="round" fill="none"/>
 ${z.map((v,j)=>`<circle cx="${j*24+8}" cy="${y(v)}" r="3" fill="#008561"><title>Tuần ${j+1} · ${cash(v)}</title></circle>`).join('')}</svg>
 <div class="between">${[1,6,11,16,21,26].map(t=>'<span class="tick">T'+t+'</span>').join('')}</div></div>`
}
function riskTrials(rows){
 if(!rows?.length)return ''
 const [first,next]=rows
 const same=first.minimum===next.minimum&&first.first!==next.first
 return `<div class="dfTrials">${rows.map((r,i)=>`<div>
 <small>${i?'Lần 2 · Kiểm tra lại':'Lần 1 · Giả định ban đầu'} · ${r.mode==='GPT'?'AI chọn':'Tại máy'}</small>
 <b>${esc(r.title)}.</b>
 <span>${r.first?'Âm từ tuần '+r.first+' · '+r.negative+' tuần âm':r.breach?'Dưới đệm từ tuần '+r.breach:'Giữ đủ đệm cả kỳ'}.</span>
 <span>Đáy tuần ${r.week} · <strong>${cash(r.minimum)}</strong></span>
 <span>${r.gap?'Hụt đệm '+cash(r.gap):'Đủ đệm'}.${r.beyond?' Tiền về sau tuần 26.':''}</span>
 </div>`).join('')}</div>
 ${same?'<p class="dfEqual">Hai lần có cùng số dư thấp nhất nhưng thời điểm bắt đầu âm khác nhau.</p>':''}`
}
