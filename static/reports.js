// Only the authorized RM can fetch a complete report. No browser-side persistence.
const rpTime=t=>new Date(t).toLocaleString('vi-VN',{day:'2-digit',month:'2-digit',year:'numeric',hour:'2-digit',minute:'2-digit',second:'2-digit'})
const rpVersion=v=>v?'Bản '+v:'Dựng lại từ phiếu cũ'
const rpWarning=q=>q.changed?'<p class="rpAlert">Hồ sơ tham chiếu đã thay đổi. Đối chiếu lại với dữ liệu hiện tại.</p>':''
function rpPreview(i){
 const q=i.report
 if(!q)return ''
 if(q.invalid)return '<p role="alert" class="rpAlert">Không thể xác nhận tính toàn vẹn của bản tổng hợp. Hãy kiểm tra nhật ký trước khi tiếp tục.</p>'
 if(!q.live)return `<div class="rpEarlier">Khách đang bổ sung · ${btn('ivReport:'+q.version,'Xem bản '+q.version+' đã gửi','History','lnk')}</div>`
 const time=q.submitted?' · '+rpTime(q.submitted):''
 return `<section class="card rpPreview">
 <div class="rpTop"><h2>${ic('FileText',19)} Tổng hợp phỏng vấn</h2><span>${rpVersion(q.version)}${time}</span></div>
 <p class="rpLead">${emphasis(q.summary)}</p>
 ${q.version>1?`<p class="rpChange">${q.changes?q.changes+' mục thay đổi':'Không đổi dữ kiện'} so với bản ${q.version-1}</p>`:''}
 ${rpWarning(q)}
 ${q.rationale?'':`<div class="rpFocus"><strong>${ic('ScanSearch',16)} Cần xác minh trước</strong><p>${emphasis(q.priority.task)}</p></div>`}
 <div class="rpActions">${btn('ivReport:'+q.version,'Xem bản tổng hợp','','btn primary','ArrowRight')}
 ${q.reviewed?`<span>Rà soát lúc ${rpTime(q.reviewed)}</span>`:'<span>Chỉ dành cho RM</span>'}</div></section>`
}
function rpDocument(q){
 const f=q.fields
 const info=x=>esc(x.display)+(x.approx?' <small>Ước tính</small>':'')
 const field=x=>`<div class="rpLine"><span>${esc(x.label)}</span><b>${info(x)}</b><small>${x.turn?'Lượt '+x.turn:'Phiếu cũ'}</small></div>`
 const metric=x=>`<div class="rpEntry"><div class="rpSplit"><b>${esc(x.title)}</b><strong>${esc(x.display)}</strong></div>
 <p>${esc(x.why)}</p><small>${x.approx?'Có số ước tính · ':''}${x.turns.length?'Lượt '+x.turns.join(', ')+' · ':''}${x.inputs.map(k=>esc(f[k].label)).join(' · ')}</small></div>`
 const change=x=>`<div class="rpLine"><span>${esc(f[x.key].label)}</span><b>${x.old==null?'Mới':esc(x.old)+(x.approx?' (ước tính)':'')} → ${info(f[x.key])}</b><small>Lượt ${f[x.key].turn}</small></div>`
 const audit=x=>`<div class="rpEntry"><small>Lượt ${x.turn} · ${rpTime(x.when)} · ${esc(ivSource(x))}</small>
 <p>${emphasis(x.prompt)}</p>${x.basis?`<small>Lý do hỏi · ${esc(x.basis)}</small>`:''}
 <p><b>${x.approx?'Ước tính':'Khách khai'} · </b>${esc(x.text)}</p>
 ${x.edits.map(a=>`<p class="rpChange">${esc(a.label)} · ${esc(a.old)} → ${esc(a.value)}</p>`).join('')}${(x.impact||[]).map(d=>`<p>${esc(d.title)} · ${d.before==null?'':esc(d.before)+' → '}${esc(d.after)}</p>`).join('')}</div>`
 const check=x=>`<div class="ivCheck rpEntry"><div><b>${esc(x.label)}</b><span class="ivTag ${x.status}">${ivStateLabel[x.status]}</span></div><p>${esc(x.detail)}</p>${x.source?`<small>${esc(x.source)}</small>`:''}</div>`
 const docs=(a,b)=>b.length?`<p><b>${a} · </b>${esc(b.join(', '))}</p>`:''
 const state=q.reviewed?'Đã rà soát'+(q.reviewer?' bởi '+q.reviewer:'')+' · '+rpTime(q.reviewed):q.live?'Chờ RM rà soát':'Bản lưu · Đã có yêu cầu bổ sung'
 return `<article class="rpDocument">
 <div class="rpSplit"><strong>De Fuste · ${esc(q.case)} · ${rpVersion(q.version)}</strong><span>${q.submitted?rpTime(q.submitted):'Chưa lưu mốc gửi'}</span></div>
 <small>${esc(state)}</small>
 ${!q.version?'<p class="rpAlert">Dựng từ lời khai cũ và hồ sơ hiện có. Chưa có bản lưu tại thời điểm gửi.</p>':''}
 ${rpWarning(q)}
 <h3>${esc([q.kind,q.industry?'Ngành hồ sơ '+q.industry:'',f.specialty||f.activity?'Khách khai '+(f.specialty?.display||f.activity?.display):''].filter(Boolean).join(' · '))}</h3>
 <p class="rpLead">${emphasis(q.summary)}</p>
 ${f.purpose?`<p><b>Mục đích tự khai · </b>${esc(f.purpose.display)}</p>`:''}
 <small>${q.route==='new'?'Chưa liên kết hồ sơ ngân hàng. Thông tin do khách cung cấp.':'Lời khai được giữ tách biệt với dự báo 26 tuần.'} Chưa phải quyết định tín dụng.</small>
 ${q.version>1?`<h3>Thay đổi so với bản ${q.version-1}</h3>${q.changes.map(change).join('')||'<p>Khách không thay đổi dữ kiện.</p>'}`:''}
 ${q.commentary&&!q.rationale?.brief?dfStory(q.commentary,null,q.commentary):''}
 ${dfRationale(q.rationale,q.statement,null,q.commentary)}
 <h3>RM cần xác minh</h3>
 <ol>${q.steps.map(x=>`<li>${emphasis(x.task)}</li>`).join('')}</ol>
 ${docs('Hồ sơ còn thiếu',q.missing)}${docs('Chờ kiểm tra',q.pending)}
 <h3>Tính từ lời khai</h3>
 ${Object.values(q.metrics).map(metric).join('')||'<p>Chưa đủ dữ kiện để tính.</p>'}
 <h3>Rủi ro và giả định</h3>
 ${q.notes.map(x=>`<div class="rpEntry"><b>${esc(x.title)}</b><p>${emphasis(x.body)}</p></div>`).join('')}
 <h3>Thông tin khách đã xác nhận</h3>${Object.values(f).map(field).join('')}
 ${q.route!=='new'&&q.checks.length?`<h3>Đối chiếu ${q.version?'khi gửi':'hiện tại'}</h3>${q.checks.map(check).join('')}<small>Gần khớp khi khách khai tròn triệu và lệch tối đa 500.000 đ. Khớp số liệu vẫn cần xác minh chứng từ.</small>`:''}
 <details class="rpTrail"><summary>Nguồn từ hội thoại · ${q.count} lượt</summary>${q.trail.map(audit).join('')}</details>
 <footer>Khách đồng ý chia sẻ · ${rpTime(q.started)}<br>Quy tắc tổng hợp ${esc(q.rules)}${q.hash?` · Phiên ${esc(q.session)}<br>SHA-256 · ${esc(q.hash)}`:''}</footer>
 </article>`
}
async function rpOpen(c,v,printing=false){
 const q=await post('interview/report',{version:+v,printing})
 if(S.c!==c||S.page!=='intake'||isCustomer())return
 if(printing){
   const sheet=document.createElement('div')
   sheet.id='rpPrint'
   sheet.innerHTML='<h2>Tổng hợp phỏng vấn · Nội bộ RM</h2>'+rpDocument(q)
   sheet.querySelector('details').open=true
   document.body.append(sheet)
   try{window.print()}finally{sheet.remove()}
   return
 }
 const total=c.intake.report.version
 const versions=total<2?'':`<div class="rpVersions">${Array.from({length:total},(_,j)=>btn('ivReport:'+(total-j),'Bản '+(total-j),'','btn '+(q.version===total-j?'primary':''))).join('')}</div>`
 const review=q.live&&!q.reviewed?btn('ivReview','Rà soát phiếu','FileCheck2','btn primary'):''
 show('Tổng hợp phỏng vấn',versions+rpDocument(q),btn('ivPrint:'+q.version,'In / Lưu PDF')+review)
 $('#overlay dialog').classList.add('rpModal')
}
