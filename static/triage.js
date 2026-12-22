// Statement previews live only in this dialog. A confirmed aggregate has a separate revision.
function dfQuick(c,i){
 const ref=i.quickDefaults
 const field=(name,label,type='number',required=false)=>`<label>${label}${required?' *':''}<input name="${name}" type="${type}" ${type==='date'?'min="2026-12-03" max="2027-12-31"':'inputmode="numeric" min="'+(['cash','debt'].includes(name)?0:1)+'" max="100000000000" step="1" placeholder="Nhập số đồng"'} value="${ref[name]??''}" ${required?'required':''}><small data-quick-hint>${ref[name]!=null?'Từ hồ sơ · '+(type==='date'?ref[name].split('-').reverse().join('/'):cash(ref[name])):''}</small></label>`
 const select=(name,label,items,required=false)=>`<label>${label}${required?' *':''}<select name="${name}" ${required?'required':''}><option value="">${required?'Chọn mục đích':'Chưa rõ'}</option>${items.map(v=>`<option>${v}</option>`).join('')}</select></label>`
 return `<section class="card dfQuick"><header>${ivMark()}<div><h2>Xác nhận nhu cầu vốn</h2><p>${esc(c.name)} · ${esc(i.identity.industry)}</p></div>${btn('ivStop','Dừng','','lnk')}</header>
 <p>Sửa số liệu nếu có thay đổi. Bạn có thể bỏ trống các mục chưa rõ và bổ sung sao kê sau khi ghi vào phiếu.</p>
 <form id="dfConfirm"><div class="dfGrid">
 ${select('purpose','Dùng vốn để làm gì?',['Tiền hàng','Vận hành','Đầu tư'],true)}${field('due','Ngày cần tiền','date',true)}
 ${field('bill','Tổng phải thanh toán','number',true)}${field('cash','Tiền thực sự dùng được','number',true)}
 ${field('need','Số tiền muốn vay')}${field('debt','Trả nợ mỗi tháng')}</div>
 <details class="dfOptional" open><summary>Nguồn tiền sẽ về · nếu đã biết</summary><div class="dfGrid">
 ${field('incoming','Số tiền dự kiến thu')}${field('payday','Ngày dự kiến thu','date')}
 ${select('source','Căn cứ khoản thu',['Hóa đơn','Hợp đồng','Phiếu đối soát','Chỉ xác nhận bằng lời, chưa có chứng từ'])}</div></details></form>
 <small>* Bắt buộc · Đơn vị đồng · Ngày theo dữ liệu mẫu từ 03/12/2026 đến 31/12/2027</small>
 <div class="dfActions">${btn('ivTalk','Trò chuyện thay vì điền','MessageCircle','lnk')}${btn('ivQuick','Ghi vào phiếu','','btn primary','ArrowRight')}</div></section>`
}
document.addEventListener('input',event=>{
 const el=event.target
 if(!el.matches('#dfConfirm input'))return
 const hint=el.parentElement.querySelector('[data-quick-hint]')
 if(hint)hint.textContent=el.value?(el.type==='date'?el.value.split('-').reverse().join('/'):cash(Number(el.value))):''
})
function dfSummary(s,all=false){
 if(!s)return ''
 const exact=v=>nfm(v,0)+' đ'
 const item=(k,v)=>`<div><span>${k}</span><b>${v==null?'Không có cột':exact(v)}</b></div>`
 const date=v=>v.split('-').reverse().join('/')
 return `<details class="dfSum" data-keep="statement" ${all?'open':''}><summary>Sao kê · ${s.count} giao dịch · ${s.format.toUpperCase()}</summary>
 <p>${date(s.start)} – ${date(s.end)} · Theo các giao dịch trong tệp</p>
 ${item('Tiền vào',s.credit)}${item('Tiền ra',s.debit)}${item('Chênh lệch',s.net)}${item('Số dư cuối',s.closing)}
 <small>${s.reconciled?'Biến động giữa các số dư liên tiếp khớp.':'Chưa đủ số dư liên tiếp để đối chiếu.'} Chưa xác minh nguồn gốc.</small>
 ${Object.keys(s.months).length>1?`<table><thead><tr><th>Tháng</th><th>Vào</th><th>Ra</th></tr></thead><tbody>${Object.entries(s.months).map(([m,r])=>`<tr><td>${m.split('-').reverse().join('/')}</td><td>${exact(r.credit)}</td><td>${exact(r.debit)}</td></tr>`).join('')}</tbody></table>`:''}</details>`
}
function dfStatement(i){
 const can=ivActive(i)&&!i.follow&&i.canContinue
 return `${dfSummary(i.statement)}${can?`<div class="dfAttach">${btn('ivUpload',i.statement?'Thay sao kê':'Đính kèm sao kê','FileText','lnk')}<span>CSV · XLSX · PDF có chữ</span></div>`:''}`
}
function dfUpload(){
 return show('Đọc sao kê',`<div class="dfFile">
 <p>Chọn sao kê <b>một tài khoản VND</b>. Dùng dữ liệu giả lập. Tệp được đọc trên máy chủ ứng dụng, không lưu bản gốc hay gửi tệp cho GPT.</p>
 <label>Chọn CSV, Excel (.xlsx) hoặc PDF có chữ<input type="file" accept=".csv,.xlsx,.pdf" id="dfFile"></label>
 <p>Ngày giao dịch, ghi nợ và ghi có hoặc một cột số tiền có dấu. Có thể thêm số dư sau giao dịch.</p>
 <a href="/static/sao-ke-mau.csv" download>Tải sao kê mẫu</a> · Tối đa 2 MB và 2.500 giao dịch.
 <p id="dfFileNote" role="status">Chỉ khi bạn bấm chia sẻ, chuyên viên mới thấy bản tổng hợp.</p></div>`,btn('close','Hủy')+btn('ivPreview','Đọc và xem trước','ScanSearch','btn primary'))
}
async function dfPreview(c){
 const el=$('#dfFile'), file=el?.files[0], note=$('#dfFileNote'), button=$('[data-a="ivPreview"]')
 if(!file||!/\.(csv|xlsx|pdf)$/i.test(file.name)||!file.size||file.size>2097152){note.textContent='Chọn CSV, XLSX hoặc PDF có chữ, tối đa 2 MB.';return}
 button.disabled=el.disabled=true
 note.innerHTML=inlinePending('Đang kiểm tra các cột, ngày và số dư')
 try{
  const res=await fetch('/api/interview/statement',{method:'POST',headers:{'Accept-Language':language.code,'x-von-kip':'1','x-case-id':c.id,'x-case-rev':String(c.rev),'x-preview-consent':'1','x-statement-type':file.name.split('.').pop().toLowerCase(),'content-type':'application/octet-stream'},body:file})
  const data=await res.json()
  if(!res.ok)throw Error(data.detail||'Không đọc được tệp.')
  if(!el.isConnected||c.id!==S.c?.id||c.rev!==S.c?.rev){if(el.isConnected)note.textContent='Hồ sơ đã thay đổi. Vui lòng mở lại.';return}
  show('Kiểm tra trước khi chia sẻ',dfSummary(data.summary,true)+`<p>${c.intake.statement?'Bản này thay tổng hợp hiện tại. Bản đã gửi trước đây vẫn giữ nguyên. ':''}Chuyên viên chỉ nhận các số tổng hợp ở trên. Nếu sai, hãy chọn lại tệp. Xem trước có hiệu lực 5 phút.</p>`,btn('ivUpload','Chọn lại')+btn('ivShare','Chia sẻ với RM','Send','btn primary'))
  $('[data-a="ivShare"]').dataset.receipt=data.receipt
 }catch(e){note.textContent=e.message;note.setAttribute('role','alert')}
 finally{el.disabled=button.disabled=false}
}
function dfRationale(q,statement,i=null,note=null){
 if(!q)return ''
 const focus=q.brief?.next||q.next, pending=i?.follow
 const act=i&&i.status!=='reviewed'&&i.canContinue&&!i.report?.invalid&&!pending
 return `<section class="dfReason ${i?'card':''}">
 ${q.brief?dfStory(q.brief,i,note):`<div class="dfTop">${ic('ScanSearch',18)}<b>Nhận định cho RM</b><span>${i&&!i.report?.live?'Đang cập nhật':'Tổng hợp'} · ${q.turn} lượt</span></div>
 <div class="dfIntro"><span>${esc(q.context)}</span><h3>${emphasis(q.lead)}</h3></div>`}
 ${focus?`<div class="dfNext"><b>${pending?'Đang chờ khách trả lời':i?.status==='reviewed'?'Lưu ý khi đối chiếu':'Câu hỏi nên gửi khách'}</b>${q.brief?'':`<p>${esc(focus.why)}</p>`}<strong>${esc(focus.text)}</strong>${act?btn('ivPrompt:'+focus.key,'Xem và gửi câu hỏi','MessageCircle','btn'):''}</div>`:'<p class="dfClear">Đã có các dữ kiện chính. RM cần kiểm tra căn cứ trước khi tư vấn.</p>'}
 ${i?`<details class="dfProofFold" data-keep="basis"><summary>${ic('FileText',16)} Xem căn cứ và phép tính · ${q.turn} lượt ${ic('ChevronDown',16)}</summary>`:''}
 ${q.rows.length?`<div class="dfProofSteps">${q.rows.map((r,n)=>`<details data-keep="reason${n}" ${!i?'open':''}><summary><span>${n+1}</span><b>${esc(r.title)}</b>${r.attention?'<i aria-label="Cần kiểm tra"></i>':''}${ic('ChevronDown',16)}</summary><div><p>${emphasis(r.proof)}</p><strong>${emphasis(r.impact)}</strong><small>${r.turns.length?'Căn cứ từ lượt '+r.turns.join(', '):'Theo phiếu hiện tại'}</small></div></details>`).join('')}</div>`:''}
 ${i?'</details>':''}
 ${dfSummary(statement,!i)}
 ${q.missing.length?`<p class="dfMissing">Còn thiếu · ${q.missing.map(esc).join(' · ')}</p>`:''}
 </section>`
}
