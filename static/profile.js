/* Read-only RM evidence check. Model output is limited to current check keys. */
const pfText=(vi,en)=>language.code==='en'?en:vi
function profileLocale(){
 const panel=$('.pfWrap'),requests=$('.pfRequests')
 if(panel&&S.c?.profileCheck){
   const opened=panel.querySelector('details[open]')
   panel.outerHTML=profilePage(S.c)
   if(opened&&$('.pfWrap details'))$('.pfWrap details').open=true
 }
 if(S.c?.profileCheck){
   const c=S.c
   for(const n of document.querySelectorAll('.pfNotice'))n.outerHTML=profileNotice(c)
   const lab=$('.pfLab')
   if(lab)lab.outerHTML=profileLab(c)
   const hints=$('.pfHints')
   if(hints)hints.outerHTML=profileHints(c)
 }
 if(requests&&S.c?.docs){
   const opened=requests.open
   requests.outerHTML=profileRequests(S.c)
   if(opened&&$('.pfRequests'))$('.pfRequests').open=true
 }
}
function pfCheck(key,c){
 const t=pfText,p=c.profileCheck
 const docs=c.docs.filter(d=>p.missing.includes(d.code)).map(d=>language.text(d.name))
 return ({
   documents:t('Cần đối chiếu thêm','Still needed')+' · '+(docs.join(' · ')||t('Kiểm tra danh mục chứng từ tại nguồn.','Check the source document list.')),
   check_received:t('Đối chiếu bản đã nhận với chứng từ gốc trước khi đánh dấu đã kiểm tra.','Match the received copy to the original before marking it checked.'),
   cash_evidence:t('Đối chiếu tiền thực thu. Khách có thể cung cấp sao kê hoặc lịch sử nhận tiền qua QR cho cùng kỳ không?','Check cash received. Can the owner provide statements or QR payment records for the same period?'),
   sales_evidence:t('Đối chiếu doanh thu và chi phí. Có thể so khớp sổ bán hàng với hóa đơn và tờ khai thuế nào?','Check revenue and expenses. Which invoices and tax returns can be reconciled with the sales ledger?'),
   collection_date:t('Khoản phải thu chưa có ngày cụ thể. Bên mua xác nhận trả vào ngày nào?','The receipt has no exact date. When has the buyer agreed to pay?'),
   bill:t('Xác minh số tiền phải trả, ngày đến hạn và phần tiền có thể sử dụng trước hạn.','Confirm the bill, its deadline and cash the owner can use before then.'),
   repayment:t('Xác minh bên trả, ngày thu, số tiền và chứng từ cho nguồn trả nợ.','Verify the payer, date, amount and proof for the expected repayment source.'),
   review:p.portal?t('Cần phiếu khách đã gửi và bước rà soát của RM trước khi dự báo.','The owner must submit the form and an RM must review it before forecasting.'):t('Đối chiếu ngoài cổng SME và cập nhật chứng từ tại nguồn.','Reconcile outside the SME portal and update the source records.'),
   forecast:t('Có thể phân tích dòng tiền. Kiểm tra nghĩa vụ hiện có và nguồn trả trước khi tư vấn.','Cash flow analysis is available. Check existing commitments and repayment evidence before advising.')
 })[key]
}
function pfDoc(d,c,customer=false){
 const t=pfText
 const states={co_san:t('Đã có','On file'),thieu:t('Còn thiếu','Missing'),requested:t('Đã yêu cầu','Requested'),received:t('Chờ kiểm tra','Awaiting review'),checked:t('Đã kiểm tra mẫu','Sample checked')}
 const action=customer?(d.state==='requested'?['submit',t('Nộp mẫu','Submit sample')]:null):
   !c.profileCheck.portal?null:d.state==='thieu'?['request',t('Yêu cầu','Request')]:d.state==='received'?['verify',t('Kiểm tra','Review')]:null
 const ok=['co_san','checked'].includes(d.state)
 return `<div class="pfDoc ${ok?'pfOk':''}">${ic(ok?'CircleCheck':'FileText',17)}
 <div><strong>${esc(language.text(d.name))}</strong><small>${states[d.state]||t('Cần xác minh','Check required')}</small></div>
 ${action?btn(action[0]+':'+d.code,action[1],'','btn pfAction'):''}</div>`
}
function profileRequests(c){
 const requested=c.docs.filter(d=>['requested','received','checked'].includes(d.state))
 return requested.length?`<details class="pfRequests" data-keep="requested"><summary>${pfText('Yêu cầu chứng từ từ RM','Document requests from your RM')} · ${requested.length}</summary>
 ${requested.map(d=>pfDoc(d,c,true)).join('')}</details>`:''
}
function profilePage(c){
 const p=c.profileCheck,t=pfText
 const needs=p.missing.length+p.absent.length
 const submitted=p.phase==='submitted'
 const primary=p.locked?(p.portal?btn('intake',submitted?t('Xem phiếu đã gửi','Open submitted form'):t('Trao đổi nhu cầu vốn','Funding needs'),'MessageCircle','btn primary'):''):
   btn('lab',t('Phân tích 26 tuần','Analyze 26 weeks'),'Sparkles','btn primary')
 const heading=p.locked?(p.portal?t('Cần rà soát phiếu tự khai','Intake review required'):t('Cần đối chiếu tại nguồn','Source review required')):
   needs||p.pending.length?t('Có thể dự báo, cần bổ sung căn cứ','Forecast available with evidence gaps'):t('Có thể phân tích dòng tiền','Ready for cash flow analysis')
 const why=p.locked?t('Khi tiếp nhận, hồ sơ thiếu cả sao kê và báo cáo tài chính. ','At intake, both account statements and financial reports were missing. ')+pfCheck('review',c):
   p.phase==='reviewed'?t('RM đã rà soát phiếu. Lời khai vẫn cần được kiểm chứng.','The RM reviewed the form. Verify the owner’s declarations separately.'):
   t('Kiểm tra nguồn trả và yêu cầu của từng sản phẩm trước khi tư vấn.','Check repayment evidence and individual product requirements before advising.')
 const rank={received:0,thieu:1,requested:2,checked:3,co_san:4}
 const docs=[...c.docs].sort((a,b)=>rank[a.state]-rank[b.state])
 const fields={bill:t('Khoản chi','Bill'),cash:t('Tiền khả dụng','Available cash'),due:t('Hạn chi','Payment date'),incoming:t('Phải thu','Receivable'),payday:t('Ngày thu','Collection date')}
 return `<div class="pfWrap" translate="no"><header class="pfHead"><div><small>${esc(c.id)} · ${esc(c.name)}</small><h1>${t('Kiểm tra hồ sơ','Analyze profile')}</h1></div>${btn('history',t('Nhật ký','Activity log'),'History','lnk')}</header>
 <section class="pfStatus"><div><h2>${ic(p.locked?'LockKeyhole':'CircleCheck')}${heading}</h2><p>${why}</p></div>${primary}</section>
 <div class="pfGrid"><section class="pfCard"><div class="pfHead"><h2>${t('Chứng từ','Documents')}</h2><b>${p.available}/${p.total} ${t('đã có','on file')}</b></div>
 ${docs.map(d=>pfDoc(d,c)).join('')}
 ${p.absent.length?'<p>'+t('Thiếu dòng chứng từ tại nguồn. Hãy kiểm tra dữ liệu đầu vào.','A source document row is missing. Review the source records.')+'</p>':''}
 ${!p.portal?'<p>'+t('Chưa có tài khoản cổng SME. Sao chép để liên hệ ngoài ứng dụng.','No SME portal account. Copy the checklist for follow-up outside the app.')+'</p>':''}
 ${needs||p.pending.length?btn('pfCopy',t('Sao chép danh sách cần kiểm tra','Copy verification list'),'Copy','lnk'):''}
 <div id="pfCopyStatus" role="status"></div></section>
 <div class="pfSide"><section class="pfCard"><h2>${t('Bước tiếp theo','Next steps')}</h2>
 ${p.checks.filter(k=>!['documents','review','forecast'].includes(k)).slice(0,2).map(k=>'<p class="pfPoint">'+esc(pfCheck(k,c))+'</p>').join('')||'<p>'+esc(pfCheck(p.locked?'review':'forecast',c))+'</p>'}
 ${p.portal&&p.locked?`<details><summary>${t('Thông tin khách đã khai','Customer declarations')}</summary>${Object.entries(fields).map(([k,v])=>'<div class="pfHead"><span>'+v+'</span><b>'+(p.declared.includes(k)?t('Đã khai','Reported'):t('Chưa ghi nhận','Not recorded'))+'</b></div>').join('')}</details>`:''}
 </section>
 <section class="pfCard"><h2>${ic('Sparkles')}${t('Hỏi AI về hồ sơ','Ask AI about this profile')}</h2>
 ${profileHints(c)}</section></div></div>
 <p class="pfSub">${t('Chỉ kiểm tra tình trạng thông tin. Chưa xác nhận tính xác thực hoặc khả năng cấp tín dụng.','This checks record completeness only. Authenticity and credit eligibility remain unverified.')}</p></div>`
}
async function profileAction(action,k,c,el){
 const t=pfText
 if(!c.profileCheck)return
 if(action==='pfFill'){
   const q=el.textContent.trim()
   if(S.page!=='chat')await go('chat')
   const field=$('#question')
   if(field&&c===S.c){
     if(!field.value.trim())field.value=q
     field.focus()
   }
   return
 }
 if(S.page!=='profile')return
 if(action==='pfCopy'){
   const items=c.docs.filter(d=>['thieu','requested','received'].includes(d.state)).map(d=>language.text(d.name))
   const label=t('Đề nghị đối chiếu các chứng từ sau','Please review the following documents')
   const text=[label,...items].join('\n'),status=$('#pfCopyStatus')
   try{await navigator.clipboard.writeText(text);status.textContent=t('Đã sao chép. Chưa gửi cho khách.','Copied. Nothing sent.')}
   catch{status.textContent=text}
   return
 }
}

function profileHints(c){
 const t=pfText,p=c.profileCheck
 const questions=[t('Cần bổ sung giấy tờ nào?','Which documents are missing?'),t('Nên xác minh gì trước?','What should I verify first?')]
 if(p.checks.includes('cash_evidence'))questions.push(t('Thiếu sao kê thì đối chiếu bằng gì?','What could help verify cash receipts without statements?'))
 if(!p.checks.includes('documents'))questions.shift()
 return `<div class="pfChips pfHints" translate="no">${questions.map((q,i)=>btn('pfFill:'+i,q,'','pfChip')).join('')}</div>`
}
function profileNotice(c){
 const p=c.profileCheck,t=pfText
 if(!p||!(p.missing.length+p.absent.length+p.pending.length||p.locked))return ''
 const evidence=!p.locked?p.available+'/'+p.total+' '+t('chứng từ · Cần đối chiếu thêm','documents on file · Review needed'):
   p.missing.length||p.absent.length?pfCheck('documents',c):p.pending.length?pfCheck('check_received',c):t('Phiếu tự khai','Intake form')
 return `<div class="pfNotice" translate="no"><div><strong>${esc(evidence)}</strong>
 ${p.locked?'<span>'+pfCheck('review',c)+'</span>':''}</div>
 ${btn('profile',t('Kiểm tra hồ sơ','Analyze profile'),'FileCheck2','btn')}</div>`
}
function profileLab(c){
 const t=pfText
 return `<div class="pfLab jHome" translate="no"><section class="jIntro"><div class="jHero"><div>
 <div class="jKicker">${esc(c.id)} · ${esc(c.name)}</div>
 <h2>${t('Cần xác minh trước khi dự báo','Verify the evidence before forecasting')}</h2>
 <div class="dfLaunch">${btn('profile',t('Kiểm tra hồ sơ','Analyze profile'),'FileCheck2','btn dfGo')}${btn('chat',t('Hỏi AI','Ask AI'),'MessageCircle','btn dfStep')}</div>
 </div><div class="dfGuide"><div><i>${ic('Files',20)}</i><div><b>${c.profileCheck.available}/${c.profileCheck.total} ${t('chứng từ','documents on file')}</b><small>${esc(c.profileCheck.checks.includes('documents')?pfCheck('documents',c):t('Đối chiếu bản gốc','Check originals'))}</small></div></div>
 <div><i>${ic('LockKeyhole',20)}</i><div><b>${t('Dự báo 26 tuần','26-week forecast')}</b><small>${pfCheck('review',c)}</small></div></div>
 </div></div></section></div>`
}
function profileTurn(c,q,checks){
 const parts=checks.map(k=>pfCheck(k,c))
 return {tool:'evidence',writer:'GPT',query:q,lead:parts[0],reasoning:parts.slice(1).map(text=>({text,refs:[]})),
   blocks:[],facts:{},extra:{},decision:'',ask:''}
}
