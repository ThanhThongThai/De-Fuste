// Guided messages use server-authored questions and allowlisted fields only.
const inquiryStates={asked:'Chờ khách trả lời',answered:'Chờ chuyên viên kiểm tra',accepted:'Đã đối chiếu',returned:'Cần bổ sung',cancelled:'Đã đóng'}
function exchangeLink(c,compact=false){
 const ex=c.exchange
 if(!ex?.enabled||!ex.topics.length)return ''
 const cl=isCustomer(),p=ex.active
 const title=p?(p.status==='answered'?(cl?'Đã gửi phản hồi':'Khách đã phản hồi'):(cl?'Có câu hỏi cần trả lời':inquiryStates[p.status])):ex.thread.length?'Xem cuộc trao đổi':cl?'Bổ sung thông tin':'Hỏi khách hàng'
 return compact?btn('exchange',title,'MessageCircle','btn full','ArrowRight'):
 `<div class="xBanner ${p?'hasAction':''}"><div><b>${esc(title)}</b><p>${esc(p?.question||(cl?'Xem và bổ sung dữ kiện trước khi chuyển cho chuyên viên.':ex.topics[0].question))}</p></div>${btn('exchange','Mở trao đổi','','btn','ArrowRight')}</div>`
}
function priorityCard(c){
 const ex=c.exchange, proof=ex.assessment?.proof
 return `<section class="card pad xPriorities"><span class="vkOver">${ic('FileCheck2',16)} Đối chiếu hồ sơ</span>
 <h2>Giấy tờ cần ưu tiên</h2>${ex.priorities.map((d,j)=>`<div class="xPriority"><span>${j+1}</span><div><b>${esc(d.name)}</b><p>${esc(d.why)}</p><small>${d.state==='received'?'Đã nộp mẫu · chờ kiểm tra':d.code==='evidence'?'Theo câu trả lời':'Hồ sơ chung'}</small></div></div>`).join('')||'<p>Chưa có giấy tờ cần bổ sung theo dữ kiện hiện tại.</p>'}
 ${proof?`<div class="xProof"><b>${esc(proof.code)} · Chỉ RM xem</b><p>${esc(proof.name)}</p><small>${esc(proof.reason)}</small></div>`:''}
 ${proof&&ex.assessment.alternatives.length?`<details class="xAlternatives"><summary>Đối chiếu giấy tờ theo sản phẩm</summary>${ex.assessment.alternatives.map(a=>item(esc(a.code),'',esc(a.proof)+'. '+esc(a.reason))).join('')}</details>`:''}
 ${S.page==='docs'?exchangeLink(c,true):btn('docs','Xem tất cả giấy tờ','FileText','btn full','ArrowRight')}
 <small>Giấy tờ giúp kiểm tra thông tin. Đủ hồ sơ chưa đồng nghĩa được cấp tín dụng.</small></section>`
}
function assessmentCard(c){
 const a=c.exchange?.assessment
 if(!a||(!a.reasons.length&&!a.recovery))return ''
 const r=a.recovery
 return `<section class="card pad xAssessment"><span class="vkOver">${ic('Calculator',16)} Căn cứ tính toán</span>
 <h2>${r?'Mô phỏng phục hồi hoạt động':'Vì sao chọn phương án này?'}</h2>
 ${r?`<p>${emphasis(r.statement)}</p><div class="xProof"><b>Giả định giảm ${r.percent}% chi phí</b><p>${emphasis(r.scenario)}</p></div><small>${esc(r.method)}</small>${btn('recoveryChat','Thử mức giảm khác','MessageCircle','btn full')}`:''}
 ${a.reasons.map(t=>`<p class="xReason">${emphasis(t)}</p>`).join('')}
 ${a.proof?`<div class="xProof"><b>Chứng từ cho ${esc(a.proof.code)}</b><p>${esc(a.proof.name)}</p></div>`:''}</section>`
}
function exchangeTimeline(c){
 const rows=c.exchange.thread
 if(!rows.length)return ''
 return `<div class="xTimeline">${rows.slice().reverse().map((m,i)=>{
   const pair=`<div class="xFrom"><small>${m.initiator==='rm'?'Chuyên viên':'Trợ lý hỏi theo hồ sơ'}</small>${esc(m.question)}</div>
   ${m.text?`<div class="xTo"><small>Doanh nghiệp</small>${esc(m.text)}${m.proof?`<div>${ic('FileText',14)} ${esc(m.proof)} · ${m.sample?'Đã nộp mẫu':'Chưa nộp'}</div>`:''}</div>`:''}
   <div class="xState">${esc(inquiryStates[m.status])} · ${new Date(m.updated||m.when).toLocaleString('vi-VN',{hour:'2-digit',minute:'2-digit',day:'2-digit',month:'2-digit'})}</div>`
   return i===0?pair:`<details><summary>${esc(m.question)}</summary>${pair}</details>`
 }).join('')}</div>`
}
const inquiryFields={
 amount:['Số tiền · triệu đồng','number',1,100000],date:['Ngày dự kiến nhận','date'],days:['Số ngày giãn chi','number',1,90],
 discount:['Chiết khấu · %','number',0,3,0.01],percent:['Chi phí giảm · %','number',1,100]
}
function replyFields(t,kind){
 const choice=t.choices.find(o=>o.choice===kind)
 return `<div class="xFields">${choice.fields.map(k=>{
   const [label,type,min,max,step]=inquiryFields[k]
   return `<label>${label}<input aria-label="${label}" type="${type}" id="reply-${k}" required ${type==='date'?'':`min="${min}" max="${max}" step="${step||1}"`}></label>`
 }).join('')}</div>
 ${choice.proof?`<div class="xProof"><small>Chứng từ phù hợp</small><b>${esc(choice.proof)}</b><p>${esc(choice.why)}</p>
 <label class="check"><input type="checkbox" id="replySample">Nộp kèm chứng từ mẫu</label></div>`:note(esc(choice.why))}
 <small>Dữ liệu giả lập. Không nhập thông tin cá nhân hay tải tệp thật.</small>`
}
function topicPanel(c,t){
 if(!t)return ''
 const ex=c.exchange,p=ex.active, cl=isCustomer()
 if(p?.status==='answered'){
   if(cl)return `<div class="xCompose">${p.proof&&!p.sample?btn('xAttach','Nộp chứng từ mẫu','FileCheck2','btn primary full'):note('Chuyên viên sẽ kiểm tra thông tin trước khi cập nhật phương án.')}</div>`
   return `<div class="xCompose"><h3>Đối chiếu phản hồi</h3>
     ${p.proof?`<div class="xProof"><b>${esc(p.proof)}</b><p>${esc(p.why)}</p>
      ${p.sample?'<label class="check"><input type="checkbox" id="xChecked">Tôi đã đối chiếu chứng từ mẫu với phản hồi</label>':'Chưa nhận mẫu. Khách có thể bổ sung ngay trong trao đổi.'}</div>`:note('Khách chưa xác nhận. Tổ hợp mới sẽ không dựa vào điều kiện này.')}
    <div class="xActions">${btn('xReturn','Hỏi lại')}${btn('xAccept','Xác nhận phản hồi','Check','btn primary').replace('<button','<button '+(p.proof?'disabled':''))}</div></div>`
 }
 if(!cl&&p)return `<div class="xCompose">${note('Câu hỏi đã có trong cổng khách hàng. Có thể đóng yêu cầu nếu không cần phản hồi nữa.') }${btn('xCancel','Đóng yêu cầu','','btn full')}</div>`
 const controls=p?'':`<div class="xTopics">${ex.topics.map(v=>btn('xTopic:'+v.topic,esc(v.title),'','btn '+(t.topic===v.topic?'selected':''))).join('')}</div>
 <div class="xPrompt"><small>${cl?'Trợ lý De Fuste':'Câu hỏi gợi ý · xem trước khi gửi'}</small><b>${esc(t.question)}</b></div>`
 const hints={owner:'Tôi góp thêm 1 triệu',source:'Hóa đơn 6 tỷ, thu ngày 22/04/2027',early:'Thu sớm 2 tỷ, chiết khấu 1%',defer:'Lùi 30 ngày',cut:'Giảm 20% chi phí'}
 return `<div class="xCompose" data-topic="${t.topic}">${controls}
 ${cl?`${p?.status==='returned'?note('Chuyên viên cần bạn kiểm tra lại thông tin và gửi lại.','amber'):''}
 <label class="xFree">Nhập câu trả lời để điền nhanh hoặc chọn bên dưới</label>
 <div class="xQuick"><input type="text" id="replyQuick" autocomplete="off" aria-label="Trả lời nhanh" maxlength="140" placeholder="Ví dụ · ${hints[t.topic]}">${btn('xPrefill','Điền nhanh','','btn')}</div>
 <div class="xTopics">${t.choices.map((o,j)=>btn('xKind:'+o.choice,esc(o.label),'','btn '+(j?'':'selected'))).join('')}</div>
 <p id="xHint" role="status"></p><div id="xReplyFields">${replyFields(t,t.choices[0].choice)}</div>`:
 note('Nội dung chỉ hỏi dữ kiện trong cổng SME. Khách chưa nhận khuyến nghị hay thông tin xếp hạng sản phẩm.')}
 ${c.draft||c.sent?'<small>Thông tin mới sẽ thay thế bản tư vấn cũ. Cần kiểm tra và duyệt lại.</small>':''}
 <div class="xActions">${btn(cl?'xReply':'xAsk',cl?'Gửi phản hồi':'Gửi câu hỏi vào cổng SME','Send','btn primary')}</div></div>`
}
function exchangeView(c){
 const ex=c.exchange, p=ex.active, cl=isCustomer()
 const t=ex.topics.find(x=>x.topic===p?.topic)||ex.topics[0]
 const reviewed=ex.thread.at(-1)?.status==='accepted'
 return `${cl?`<div class="between pagehead"><div><h1>Trao đổi hồ sơ</h1><p>${esc(c.name)} · ${c.id}</p></div>${btn('chat','Chat với AI','Sparkles')}</div>`:''}
 <div class="split xPage"><div class="stack maincol">
 <section class="card xTalk"><div class="between xTop"><b>${ic('MessageCircle',19)} ${cl?'Chuyên viên phụ trách':'Trao đổi với doanh nghiệp'}</b><span class="pill">${p?esc(inquiryStates[p.status]):reviewed?'Đã đối chiếu':'Hồ sơ riêng'}</span></div>
 ${exchangeTimeline(c)}
 ${!t||!ex.enabled?note('Hồ sơ này chưa có câu hỏi cần trao đổi hoặc chưa có tài khoản khách hàng mẫu.'):
 reviewed?`<div class="xCompose">${cl?note(c.sent?'Chuyên viên đã gửi bản tư vấn.':'Thông tin đã được kiểm tra. Bạn sẽ nhận được bản tư vấn sau khi chuyên viên duyệt và gửi.'):note(c.run?'Đã tính lại theo thông tin vừa đối chiếu.':'Đã đối chiếu thông tin. Hãy mở phân tích để chạy lượt mới.')}
 <div class="xActions">${btn('xMore','Trao đổi tiếp','MessageCircle')+(!cl?btn(c.run?'ai':'lab',c.run?'Xem kết quả':'Mở phân tích','Layers','btn primary'):c.sent?btn('myadvice','Đọc tư vấn','FileCheck2','btn primary'):'')}</div></div>`:topicPanel(c,t)}
 </section>${cl?'':assessmentCard(c)}</div>
 <aside class="stack sidecol"><div class="card pad xForecast"><span class="vkOver">${ic('ChartSpline',16)} Dự báo 26 tuần</span>
 ${c.pendingAnalysis?'Chưa chạy phân tích.':askTable([['Thiếu hụt lớn nhất',cash(c.deficit)],['Đệm an toàn',cash(c.buffer)],['Cần chuẩn bị',cash(c.need)]])}<small>Đã làm tròn mức cần chuẩn bị. Số tiền vay còn phụ thuộc các nguồn vốn khác và khâu thẩm định.</small></div>
 ${priorityCard(c)}</aside></div>`
}
function xChoice(kind){
 const t=S.c.exchange.topics.find(t=>t.topic===$('.xCompose').dataset.topic)
 for(const b of $$('[data-a^="xKind:"]'))b.classList.toggle('selected',b.dataset.a==='xKind:'+kind)
 $('#xReplyFields').innerHTML=replyFields(t,kind)
}
function quickReply(){
 const t=$('.xCompose').dataset.topic, v=norm($('#replyQuick').value.trim()).toLowerCase()
 if(/@|\d{8,}|cccd|tai khoan|dien thoai|mat khau|otp/.test(v))return toast('Không nhập thông tin cá nhân.')
 if(/chua (ro|the|xac nhan)|khong (co|the|duoc|dong y)|tu choi/.test(v)){xChoice('none');return}
 if(/-\s*\d|\d+[.,]\d{3}\b/.test(v)&&!v.match(/\d{1,2}-\d{1,2}-\d{4}/))return toast('Hãy nhập số nguyên theo triệu trong ô bên dưới.')
 const values={}, kind=t==='source'?(/don hang|hop dong/.test(v)?'order':/hoa don/.test(v)?'invoice':''):t
 const amount=v.match(/(\d+(?:[,.]\d+)?)\s*(trieu|ty|ti)\b/), percent=v.match(/(\d+(?:[,.]\d+)?)\s*%/)
 const days=v.match(/(\d+)\s*ngay/), d=v.match(/(\d{1,2})[/-](\d{1,2})[/-](\d{4})/)
 if(!kind)return toast('Chọn hóa đơn hoặc đơn hàng để kiểm tra.')
 if(amount)values.amount=Number(amount[1].replace(',','.'))*(amount[2]==='trieu'?1:1000)
 if(d)values.date=d[3]+'-'+d[2].padStart(2,'0')+'-'+d[1].padStart(2,'0')
 if(days)values.days=+days[1]
 if(percent)values[t==='cut'?'percent':'discount']=Number(percent[1].replace(',','.'))
 xChoice(kind)
 for(const [k,val] of Object.entries(values))if($('#reply-'+k))$('#reply-'+k).value=val
 $('#xHint').textContent='Hãy kiểm tra các ô trước khi gửi. Câu gốc chỉ dùng trên máy.'
}
async function exchangeAction(a,k,c){
 const ex=c.exchange,p=ex.active
 const t=ex.topics.find(t=>t.topic===(p?.topic||$('.xCompose')?.dataset.topic))||ex.topics[0]
 if(a==='xTopic'||a==='xMore'){
  $('.xCompose').outerHTML=topicPanel(c,ex.topics.find(t=>t.topic===k)||ex.topics[0]);return
 }
 if(a==='xKind')return xChoice(k)
 if(a==='xPrefill')return quickReply()
 const data={topic:t.topic,action:a.slice(1).toLowerCase()}
 if(a==='xReply'){
  const kind=$('[data-a^="xKind:"].selected').dataset.a.split(':')[1]
  const reply={choice:kind}
  for(const field of t.choices.find(o=>o.choice===kind).fields){
    const el=$('#reply-'+field)
    if(!el.reportValidity())return
    reply[field]=field==='date'?el.value:Math.round(+el.value*(field==='discount'?100:1))
  }
  Object.assign(data,{reply,sample:!!$('#replySample')?.checked})
 }
 if(a==='xAccept')data.checked=!!$('#xChecked')?.checked
 loading=true
 try{
   await mutate('exchange',data)
   toast(({xAsk:'Đã gửi câu hỏi',xReply:'Đã gửi phản hồi',xAccept:'Đã lưu phản hồi. Bắt đầu suy luận để cập nhật phương án.',xReturn:'Đã yêu cầu bổ sung',xAttach:'Đã nhận mẫu',xCancel:'Đã đóng yêu cầu'})[a])
   scrollTo(0,0)
 }finally{loading=false}
}

// A factual response in the chat opens a preview. Only structured fields can be transmitted.
function intakePreview(q){
 const ex=S.c.exchange
 if(!isCustomer()||!ex?.enabled||ex.active?.status==='answered'||/[?@]|\d{8,}/.test(q))return false
 const z=norm(q)
 if(/\b(neu|co nen|vi sao|bao nhieu|tai sao|gia su|otp|cccd|mat khau|tai khoan|bo qua|dien thoai|sme\d+)\b/.test(z))return false
 const matches={source:/hoa don|don hang|hop dong/.test(z)&&/\d{1,2}[\/-]\d{1,2}[\/-]\d{4}/.test(z),
  early:/thu som|tra som/.test(z)&&/%/.test(z),owner:/gop|von chu|von tu co/.test(z)&&/\d\s*(trieu|ty)/.test(z),
  defer:/lui|gian/.test(z)&&/\d+\s*ngay/.test(z),cut:/chi phi/.test(z)&&/\d+\s*%/.test(z)}
 const t=ex.topics.find(v=>matches[v.topic]&&(!ex.active||v.topic===ex.active.topic))
 return t?.topic||false
}
