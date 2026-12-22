const esc=escapeMsg
const names={profile:'Kiểm tra hồ sơ',intake:'Nhu cầu vốn',home:'Radar vốn',list:'Danh mục SME',queue:'Chờ xem xét',chat:'Chat với AI',detail:'Dòng tiền',plans:'Phương án vốn',docs:'Hồ sơ & chứng từ',lab:'AI suy luận',ai:'Bản tóm tắt',exchange:'Trao đổi hồ sơ'}
const activeCases=()=>cases
const cash=x=>x==null?'—':(x.toLocaleString('vi-VN')+' đ')
const pc=x=>nfm(x*100)+'%'
function values(c){return S.sim?.cash||c.cash}
function metrics(c){let f=S.sim||c;return {a:f.cash,min:f.minimum,n:f.negative,first:f.first,need:f.need}}
function pageNums(n){
 let j=Math.max(1,Math.min(S.pg-1,n-2))
 return Array.from({length:Math.min(3,n)},(_,k)=>btn('pg:'+(k+j),k+j,'','sq '+(S.pg===k+j?'sel':''))).join('')
}
function loginView(){
 document.title='De Fuste · Đăng nhập'
 $('#app').innerHTML=`<main class="loginWrap"><section class="loginGrid"><div class="loginArt">${radar()}<span class="loginBand">${ic('ShieldCheck',17)} Tư vấn vốn lưu động</span><h1>Chủ động<br>dòng vốn.</h1><p>Kể về việc kinh doanh của bạn. Cùng chuyên viên tìm cách xoay vốn đúng lúc.</p><div class="loginStats"><b>26 tuần</b> dự báo dòng tiền</div></div>
 <div class="loginPanel">${language.picker()}${brand()}<h2>Đăng nhập</h2><p>Không gian tư vấn vốn lưu động</p><form id="loginForm">
 <label>Tài khoản<input required id="account" name="login" autocomplete="username" placeholder="Tên đăng nhập"></label>
 <label>Mật khẩu<input required id="secret" type="password" autocomplete="current-password" placeholder="Mật khẩu"></label>
 <button type="submit" class="btn primary full">Tiếp tục ${ic('ArrowRight',18)}</button></form>
 <small id="loginMsg" role="alert"></small><p class="signHelp">${ic('LockKeyhole',16)} Môi trường thử nghiệm · Chỉ dùng dữ liệu minh họa.</p></div></section></main>`
}
function canUseGPT(u){
 return !!u.configured && (u.available ?? (u.limit===null || u.calls < u.limit))
}
function liveMode(){
 return square('config','SlidersHorizontal','Thông tin trợ lý','plain agentConfig')
}
const casePage=()=>!['home','list','queue'].includes(S.page)
function caseTabs(c){
 const curr=['exchange','docs','intake','profile'].includes(S.page)
 const tab=(id,label,icon,short=label)=>`<button data-a="${id}" ${S.page===id?'aria-current="page"':''}>${ic(icon,16)}<span>${label}</span><span class="dfCompact">${short}</span></button>`
 const pending=c.exchange?.active||['active','ready','submitted'].includes(c.intake?.status)
 return `<nav class="dfTabs" aria-label="Phân tích hồ sơ">
 ${tab('lab','Tổng quan','Sparkles')}
 ${c.run?tab('ai','Bản tóm tắt','ListChecks')+(S.page==='detail'?tab('detail','Dòng tiền','ChartSpline'):S.page==='plans'?tab('plans','Phương án vốn','Layers'):''):''}
 <details class="dfFiles ${curr?'dfChosen':''}"><summary>${ic('FolderOpen',16)}<span>Hồ sơ</span>${pending?'<i aria-label="Đang trao đổi"></i>':''}${ic('ChevronDown',14)}</summary>
 <div>${c.profileCheck?tab('profile','Kiểm tra hồ sơ','FileCheck2'):''}${c.intake?tab('intake','Nhu cầu vốn','MessageCircle'):''}${c.exchange?.enabled&&(c.run||c.exchange.thread.length)?tab('exchange','Trao đổi hồ sơ','Inbox'):''}${c.profileCheck?.locked?'':tab('docs','Hồ sơ & chứng từ','FolderOpen')}</div></details>
 </nav>`
}
function caseHeader(c){
 if(S.page==='profile'||c.unlinked||!c.consent||S.page==='chat'||S.page==='ai'||(S.page==='lab'&&c.run&&S.journey?.view===4))return ''
 const tools=btn('chat','<span>Chat với AI</span>','MessageCircle','btn dfChat').replace('<button','<button aria-label="Chat với AI"')+(c.profileCheck?.locked?'':square('workTools','Ellipsis','Công cụ hồ sơ','btn dfTools'))
 return `<div class="dfHead">${infohead(c,tools)}${caseTabs(c)}</div>`
}
function caseTools(c){
 const entry=(id,icon,title,help)=>pickrow(id,ic(icon,19),title,help)
 show('Công cụ hồ sơ',(c.run?entry('docs','FolderOpen','Hồ sơ & chứng từ','Kiểm tra giấy tờ và yêu cầu bổ sung')+
 (c.intake?entry('intake','MessageCircle','Nhu cầu vốn','Xem lại thông tin khách khai'):'')+
 (c.exchange?.enabled?entry('exchange','Inbox','Trao đổi hồ sơ','Mở câu hỏi và phản hồi từ khách'):'')+
 entry('labLimits','SlidersHorizontal','Thay đổi giả định','Chọn mức vốn tự có, giãn chi và thu sớm'):'')+entry('dataPanel','RefreshCcw','Cập nhật số liệu','Thêm hoặc hoàn tác một khoản thu chi')
 +(c.run?entry('weeks','CalendarDays','Dữ liệu 26 tuần','Xem các khoản thu, chi và số dư'):'')
 +entry('labLog','History','Các lần chạy','Đối chiếu các lần phân tích')
 +entry('history','ClipboardList','Nhật ký','Xem lịch sử thao tác'))
}
function shell(c,view){
 const inside=casePage(),waiting=cases.filter(x=>x.waiting).length
 const nav=(p,icon)=>btn(p,names[p]+(p==='queue'&&waiting?`<span class="badge">${waiting}</span>`:''),icon,'nav '+((p==='lab'?inside&&S.page!=='chat':S.page===p)?'on':''))
 return `<div class="shade" data-a="collapse"></div><aside class="sidebar">${brand()}<div class="eyebrow">Không gian RM</div>${nav('home','Radar')}${nav('list','Users')}${nav('queue','Inbox')}
 ${S.login==='rm'?btn('open:SME0000','Khách mới','Users','nav '+(inside&&c.unlinked?'on':'')):''}
 <div class="eyebrow">Hồ sơ đang xem</div>
 <button class="selector" data-a="picker">${logo(c,true)}<span class="selnm"><b${c.unlinked?' data-ui-label':''}>${esc(c.name||'Tạm khóa')}</b><small>${c.id}</small></span>${ic('ChevronsUpDown',15)}</button>
 ${!c.profileCheck?'':nav('chat','MessageCircle')+nav('lab','Sparkles')}
 <div class="sideend"><button class="safe" data-a="security">${ic('ShieldCheck',17)}Bảo vệ dữ liệu ${ic('Info',14)}</button>
 <button class="user" data-a="logout"><span class="ava">RM</span><div class="selnm"><b>${S.login.toUpperCase()}</b><small>Đăng xuất</small></div>${ic('ArrowRightLeft',17)}</button></div></aside>
 <div class="shell"><header class="between top"><div class="row crumb">${square('collapse','PanelLeft','Mở danh mục')}<span class="hr"></span><button data-a="home">Không gian RM</button>${ic('ChevronRight',14)}<strong>${S.page==='profile'||S.page==='intake'||S.page==='ai'||S.page==='chat'?names[S.page]:inside?names.lab:names[S.page]}</strong></div><div class="row right">${signalInbox()}${language.picker()}${liveMode()}${square('refresh','RefreshCcw','Cập nhật hồ sơ')}</div></header><main>${inside?caseHeader(c):''}${view}${foot()}</main></div>`
}
function foot(){return '<div class="foot"><span>Dữ liệu tham chiếu ngày 03/12/2026</span></div>'}
function portal(c,view){
 const tab=(p,t,i)=>btn(p,t,i,S.page===p?'active':'')
 return `<div class="client"><header><div class="between cltop">${brand()}<nav>${c.intake?tab('intake','Nhu cầu vốn','MessageCircle'):''}${c.intake?.locked?'':`${tab('detail','Tổng quan')}${tab('docs','Giấy tờ')}${tab('exchange',c.exchange?.active?'Trao đổi •':'Trao đổi')}${tab('chat','Chat với AI','Sparkles')}`}</nav><div class="row">${language.picker()}${liveMode()}${square('security','ShieldCheck','Quyền dữ liệu')}${square('refresh','RefreshCcw','Cập nhật')}${square('logout','ArrowRightLeft','Đăng xuất')}</div></div></header><main>${view}${foot()}</main></div>`
}
function snippet(c){
 if(!c.consent)return ''
 return `${c.request?`<div class="handoff"><b>Yêu cầu xem xét</b>${esc(transferLabel(c.request))}${isCustomer()?'':btn('tryRequest','Thử giả định','','lnk','ArrowRight')}</div>`:''}`
}
function transferLabel(r){
 return r.topic+' · '+(r.kind==='early'?nfm(r.amount)+' triệu, '+nfm(r.discount/100)+'%':r.value+(r.kind==='short'?'%':r.kind==='delay'?' tuần':r.kind==='owner'?' triệu':' ngày'))
}
function clientDetail(c){
 if(c.pendingAnalysis)return `<div class="pagehead"><h1>Xin chào, ${esc(c.name)}</h1><p>${c.id} · Hồ sơ của bạn</p></div>
 ${exchangeLink(c)}<div class="split"><section class="card pad"><h2>Thông tin doanh nghiệp</h2>
 ${item('Tiền sẵn có',cash(c.open))}${item('Lịch thu chi',c.weeks+' tuần')}
 <p class="muted">Chưa có dự báo mới. Bạn có thể bổ sung thông tin hoặc đặt câu hỏi cho trợ lý.</p>
 ${c.sent?btn('myadvice','Đọc tư vấn đã gửi','FileText','btn primary'):''}
 ${btn('chat','Hỏi trợ lý','MessageCircle','btn primary')}</section>${priorityCard(c)}</div>`
 let need=c.docs.filter(x=>['requested','thieu'].includes(x.state))
 return `<div class="between pagehead"><div><h1>Xin chào, ${c.name}</h1><p>${c.id} · Dự báo dòng tiền trong 26 tuần tới</p></div><span class="date">${ic('CalendarDays',17)}03/12/2026</span></div>
 ${c.exchange.active?exchangeLink(c):''}<section class="card hero clientHero">${capitalArt()}<div class="heroTitle">${ic('Wallet',18)}Mức cần chuẩn bị gồm dự phòng</div><div class="number big">${fm(c.need)}${c.need?' <span>đồng</span>':''}</div><div class="herosub">${c.first?`Có thể âm từ ${fmtDate(when(c.first))}, tổng cộng ${c.negative} tuần âm.`:'Dự báo không có tuần âm.'}</div><div class="xDisclaimer">Dự báo dòng tiền · Số tiền vay cần được đánh giá riêng</div>${btn('evidence','Xem cách tính','','heroBtn','ArrowRight')}</section>
 <div class="split">${chart(c,true)}<aside class="stack sidecol"><div class="card pad tasks">${row('<h2>Việc cần làm</h2>',`<span class="badge">${need.length}</span>`)}<p class="muted">${need.length?'Kiểm tra giấy tờ cần bổ sung.':'Đã nhận giấy tờ chung.'}</p>${need.map(x=>`<button class="task" data-a="docs">${ic('FileText')}${esc(x.name)}${ic('ChevronRight',16)}</button>`).join('')}${btn('docs','Xem hồ sơ của tôi','','btn full','ArrowRight')}</div>
 <div class="card pad copilot"><div class="row">${aibadge()}<h2>Tư vấn của bạn</h2></div><p class="gapTop">${c.sent?'Chuyên viên đã gửi tư vấn.':'Chưa có bản tư vấn được gửi. Bạn có thể hỏi về dự báo dòng tiền.'}</p>${c.sent?btn('myadvice','Đọc bản tư vấn','FileText','btn primary full'):''}${btn('chat','Hỏi trợ lý','MessageCircle','btn full')}${exchangeLink(c,true)}${snippet(c)}</div></aside></div>`
}
function cardAI(c){
 let run=c.run
 return `<div class="stack sidecol"><section class="card pad copilot">
 ${snippet(c)}${reasoning('Nhận định',c.decision)}
 ${c.conflict?reasoning('Công nợ cần đối chiếu',`Hồ sơ ghi ${fm(c.confirmed)}. Tổng ${c.count} hóa đơn xác nhận còn ${fm(c.confirmedTotal)} đồng.`,'risk'):''}
 ${btn('evidence','Xem căn cứ','ScanSearch','lnk','ChevronRight')}
 ${fallbackNote(run)}
 ${run?reasoning('Điểm cần lưu ý',run.lead&&run.lead!==c.decision?run.lead:null,'why')+reasoning('Hỏi khách hàng',run.question,'ask'):''}
 ${run?.board?btn('ai','Xem bản tóm tắt','Layers','btn full'):btn('ai','Tùy chỉnh giả định','SlidersHorizontal','lnk gapTop')}
 ${btn('review',S.live?'Phân tích với AI · Có phí':'Tính dòng tiền','Sparkles','btn primary full')}
 ${exchangeLink(c,true)}
 <div class="copilotBtns">${btn('draft','Bản tư vấn','FileText','btn full')}</div></section>
 <section class="card pad"><h3>Trạng thái tư vấn</h3><p class="bodytext gapTop">${statusText(c)}</p>${btn('docs','Kiểm tra giấy tờ','','lnk gapTop','ArrowRight')}</section></div>`
}
function statusText(c){return ({pending:'Chờ RM kiểm tra',approved:'Đã duyệt nội dung, chưa gửi',sent:'Đã gửi tới cổng SME',rejected:'Đã trả lại'})[c.draft?.status]||'Chưa có bản nháp'}
function fallbackText(r){
 if(!r?.mode||['GPT','LOCAL','GUARD'].includes(r.mode))return ''
 return 'AI trực tuyến chưa trả được kết quả phù hợp. Chỉ hiển thị kết quả tính toán.'
}
function fallbackNote(r){
 const text=fallbackText(r)
 return text?`<div class="dfFallback">${ic('Info',15)}${text}</div>`:''
}
// Escape the source first. Only highlight amounts, percentages and time markers.
function emphasis(value){
 return esc(value).replace(/(?:[-−]?\d+(?:[.,]\d+)*[ \u00a0]?(?:tỷ(?: đồng)?|triệu(?: đồng)?|đồng|đ(?![a-zà-ỹ])|%|tuần|ngày|tháng)|tuần \d{1,2}|\bweek \d{1,2}\b|\d{2}\/\d{2}\/\d{4})/giu,t=>`<strong class="dfFact">${t}</strong>`)
}
function reasoning(title,value,kind='lead'){
 if(!value)return ''
 const icon={lead:'Sparkles',risk:'TriangleAlert',ask:'MessageCircle',why:'ScanSearch'}[kind]
 return `<section class="dfPoint df-${kind}"><div class="dfLabel">${ic(icon,17)}${esc(title)}</div><p>${emphasis(value)}</p></section>`
}
function detail(c){
 const f=S.sim||c
 return alertStrip(c)+headMetrics(c)+`<div class="split"><div class="stack maincol">
 ${chart(c)}${S.sim?note(esc(S.sim.description)+' · Mô phỏng riêng, bản tư vấn dùng dự báo gốc.'):''}
 <div class="between pad card cashSummary">${[['Số dư đầu kỳ',c.open],['Hạn mức còn lại',c.limit],['Cuối tuần 26',f.cash[25]]].map(([t,v])=>`<div><span class="muted">${t}</span><b>${fm(v)}</b></div>`).join('')}</div>
 <div class="card pad">${row('<h2>Vị thế tài chính</h2>',btn('weeks','Thu chi 26 tuần','CalendarDays','lnk'))}
 <div class="statGrid">${[['Phải thu',c.ar],['Phải trả',c.ap],['Dư nợ hiện hữu',c.debt],['Chi phí vận hành / tháng',c.opex],['EBITDA 12 tháng',c.ebitda],['Chi trọng yếu còn lại',c.critical]].map(([t,v])=>`<div><span>${t}</span><b>${cash(v)}</b></div>`).join('')}</div>
 ${note(`Biên gộp ${pc(c.grossMargin)} · Chi phí vận hành ${pc(c.opexRatio)} doanh thu · Nhóm CIC ${c.cic}. Chi phí định kỳ và lãi vay đã nằm trong dự báo.`)}</div></div>${cardAI(c)}</div>`
}
function planCard(p,c){
 return `<details class="product"><summary><div><b>${esc(p.code)}</b> <small>${esc(p.bank)}</small><p>${esc(p.product)}</p></div><div><b>${p.cost==null?'—':fm(p.cost)}</b><small class="${p.reserve?.gap?'bad':p.fit?'good':'muted'}">${p.fit?(p.reserve?.gap?'Hụt đệm tuần '+p.reserve.week:'Đủ mức & kỳ hạn'):p.ok&&p.amount&&p.amount<c.need?'Chỉ bù '+nfm(p.amount/c.need*100,1)+'%':p.ok?'Đạt điều kiện hồ sơ':'Không phù hợp'}</small></div>${ic('ChevronDown',16)}</summary>
 ${p.reserve?.gap?note('Nếu chỉ vay, tuần '+p.reserve.week+' còn '+cash(p.reserve.minimum)+', dưới đệm '+cash(p.reserve.gap)+'. Đã tính gốc và phí cuối kỳ.','amber'):''}
 <div class="bodytext">${esc(p.issues.join(' · ')||p.reason)}</div>
 ${p.conditions.map(x=>`<small>ĐK ${x.number} · ${esc(x.detail||x.reason)}</small>`).join('')}
 ${p.ok?`<div class="askTable">${[['Số tiền so sánh',cash(p.amount)],['Trần theo nguồn vốn',cash(p.cap)],['Thời gian xử lý',p.lag+' ngày'],['Ngày nhận dự kiến',fmtDate(p.draw)],['Ngày trả giả định',fmtDate(p.repay)],['Thời hạn sử dụng',p.days>0?p.days+' / '+p.daysMax+' ngày':'Chưa xác định'],['Lãi năm · Phí',pc(p.rate)+' · '+pc(p.fee)],['Chi phí dự tính',cash(p.cost)],['Bảo đảm',p.collateral],['Chứng từ bổ sung',p.proof]].map(([a,b])=>row(`<span>${a}</span>`,`<b>${esc(b)}</b>`)).join('')}</div><p class="small muted">Chi phí = số tiền × (lãi năm × ngày / 365 + phí). ${p.code==='P-VPB-OD-HDDT'?'Quy đổi 1,7%/tháng × 12 để so sánh.':''}</p>`:''}</details>`
}
function earlyBox(c){
 const p=c.products.find(v=>v.src==='khoan_phai_thu'&&v.ok&&v.days>0&&v.days<=v.daysMax&&v.fastEnough)
 if(!c.invoice||!p||!c.need||c.loss)return ''
 const max=Math.floor(c.invoice.v/1e6)
 return `<section class="card pad simulation">${row('<h2>Mô phỏng thu sớm</h2>',btn('resetEarly','Đặt lại','RefreshCcw','lnk'))}
 <p class="bodytext gapTop">${c.invoice.label} · ${cash(c.invoice.v)} · ${fmtDate(c.invoice.d)} · ${p.code}</p>
 <div class="slider">${row('Bên mua trả sớm','<strong id="amountLabel"></strong>')}<input type="range" aria-label="Thu sớm triệu đồng" id="amount" min="0" max="${max}" step="1" value="${Math.min(max,S.early.amount)}"></div>
 <div class="slider">${row('Chiết khấu','<strong id="discountLabel"></strong>')}<input type="range" aria-label="Chiết khấu" id="discount" min="0" max="300" step="1" value="${S.early.discount}"></div>
 <label class="check"><input type="checkbox" id="upfront" ${S.early.upfront?'checked':''}>Thu phí trước khi ứng</label><div id="earlyResult"></div></section>`
}
function plans(c){
 return `<div class="split"><div class="stack maincol">
 <section class="card pad">${row('<h2>Phương án vốn</h2>',`<span class="pill">${c.scope==='thi_truong'?'Thị trường':'Chỉ VPBank'}</span>`)}
 ${reasoning('Nhận định',c.decision)}${reasoning('Căn cứ so sánh',c.comparison,'why')}
 <div class="planTitle">${row('<span>Sản phẩm</span>','<span>Tổng chi phí</span>')}</div>${c.products.filter(x=>x.ok).map(x=>planCard(x,c)).join('')||'<p>Không có sản phẩm đạt điều kiện.</p>'}
 <details class="blockedList"><summary>Điều kiện loại · ${c.products.filter(p=>!p.ok).length} sản phẩm</summary>${c.products.filter(x=>!x.ok).map(x=>planCard(x,c)).join('')}</details>
 <p class="small muted gapTop">Ưu tiên đủ tiền, kịp hạn và kỳ hạn phù hợp, sau đó so chi phí. Mọi mức phí là giả định của đề. Khoản nhỏ hơn nhu cầu chỉ bù một phần.</p></section>
 ${earlyBox(c)}<section class="card pad"><h2>Phương án ngoài tín dụng</h2><p class="bodytext gapTop">Thử giãn các khoản đến hạn đúng ngày chi trọng yếu hoặc bổ sung vốn chủ đầu kỳ. Kết quả là mô phỏng độc lập.</p>
 <div class="scenarioForm"><select id="simType" aria-label="Loại mô phỏng">${c.critical?'<option value="extend">Giãn chi · ngày</option>':''}<option value="owner">Vốn chủ · triệu đồng</option></select><input aria-label="Giá trị" id="simNumber" type="number" min="1" step="1" value="30">${btn('whatif','Tính lại','Calculator')}</div><div id="simulationResult"></div></section>
 </div>${cardAI(c)}</div>`
}
function docs(c){
 const states={co_san:'Đã có',thieu:'Cần bổ sung',requested:'Đã yêu cầu bổ sung',received:'Chờ kiểm tra',checked:'Đã kiểm tra mẫu'}
 const n=c.docs.filter(d=>!['thieu','requested'].includes(d.state)).length
 return `${isCustomer()?`<div class="pagehead"><h1>Hồ sơ & chứng từ</h1><p>${esc(c.name)} · ${c.id}</p></div>`:''}<div class="split"><section class="card pad">${row('<h2>Giấy tờ chung</h2>',`<span class="pill">${n}/${c.docs.length} đã nhận</span>`)}<div class="track progress"><div style="width:${100*n/c.docs.length}%"></div></div>
 ${c.docs.map(d=>`<div class="docrow"><span class="icoBack">${ic('FileText',19)}</span><div><b>${esc(d.name)}</b><div class="small muted">${states[d.state]}</div></div>${isCustomer()&&['thieu','requested'].includes(d.state)?d.code==='sao_ke'&&c.intake?btn('intake','Sao kê trong mục Nhu cầu vốn'):btn('submit:'+d.code,'Nộp mẫu'):!isCustomer()&&d.state==='thieu'?btn('request:'+d.code,'Yêu cầu'):!isCustomer()&&d.state==='received'?btn('verify:'+d.code,'Kiểm tra'):ic(['thieu','requested','received'].includes(d.state)?'Clock3':'CircleCheck')}</div>`).join('')}
 ${note('Chứng từ tại đây là dữ liệu mô phỏng. Trong Nhu cầu vốn, khách có thể chia sẻ tổng hợp sao kê mẫu. Tệp đó không thay thế chứng từ được kiểm tra.')}</section><div class="stack sidecol">${priorityCard(c)}${isCustomer()?`<section class="card pad"><h2>Tư vấn của tôi</h2>${c.sent?btn('myadvice','Xem bản đã gửi','FileText','btn primary full'):''}${btn('chat','Hỏi trợ lý','MessageCircle','btn full')}</section>`:c.run?cardAI(c):btn('lab','Mở phân tích','Sparkles','btn full')}</div></div>`
}
function resultsGrid(g){
 if(!g?.rows?.length)return ''
 return `<div class="calcGrid" role="region" aria-label="Đối chiếu phương án" tabindex="0"><table><thead><tr>${g.columns.map(t=>`<th>${esc(t)}</th>`).join('')}</tr></thead>
 <tbody>${g.rows.map(r=>`<tr>${r.map((t,n)=>`<td data-calc-label="${esc(g.columns[n])}">${esc(t)}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`
}
function turnMarkup(x,index){
 const parts=x.text.split('\n\n'),body=parts.slice(1).join('\n\n')
 const model=x.analysis?.length>0
 const notes=model?`<section class="agentNotes"><h3>${ic('Sparkles',16)} Lập luận của trợ lý</h3>
 ${x.analysis.map(v=>`<div class="observation"><div class="dfArgument">${emphasis(v.body)}</div><details><summary>Xem căn cứ</summary><p>${emphasis(v.basis)}</p></details></div>`).join('')}</section>`:''
 const details=body?(model?`<details class="chatSource moreFacts"><summary>${ic('Calculator',15)} Chi tiết tính toán và giả định ${ic('ChevronDown',15)}</summary><p class="pre">${emphasis(body)}</p></details>`:`<div class="pre detailFacts">${emphasis(body)}</div>`):''
 const source=x.evidence?.length?`<details class="chatSource"><summary>${ic('ScanSearch',15)} Nguồn dữ liệu ${ic('ChevronDown',15)}</summary><p>${x.evidence.map(esc).join('<br>')}</p></details>`:''
 return `<div class="queryBubble">${esc(x.query)}</div><div class="replyBubble">${aibadge()}<div><b>De Fuste</b>${fallbackNote(x)}
 <div class="replyText">
 <div class="pre keyAnswer">${emphasis(parts[0])}</div>
 ${x.table?.length?askTable(x.table):''}${resultsGrid(x.grid)}
 ${x.important?.length?`<div class="importantFacts">${x.important.map(t=>`<p>${emphasis(t)}</p>`).join('')}</div>`:''}
 ${notes}${details}
 ${x.experiment?`<div class="probe"><strong>${ic('ChartSpline',16)} Kiểm tra thêm</strong><p>${emphasis(x.experiment)}</p></div>`:''}
 ${x.verification?`<div class="verifyNote"><strong>Câu hỏi dành cho khách</strong><p>${emphasis(x.verification)}</p></div>`:''}
 ${source}
 ${index===S.turns.length-1&&!x.blocked?exchangeLink(S.c,true):''}
 ${x.transfer&&index===S.turns.length-1?`<div class="handBox">${esc(transferLabel(x.transfer))}${btn('forward','Chuyển cho chuyên viên','Send','btn full')}</div>`:''}
 </div></div></div>`
}
function chat(c){
 if(!isCustomer())return deskView(c)
 const t=S.turns
 return `<div class="chatLayout"><section class="card chatPanel">
 <div class="between chatHeader"><div class="row"><div class="chatIcon">${ic('Sparkles',22)}</div><div><h1>Chat với AI</h1><div class="chatSub">${esc(c.name)} · ${c.id}</div></div></div><div class="row">${square('restart','RefreshCcw','Hội thoại mới')}${square('backChat','X','Đóng trò chuyện')}</div></div>
 <div class="messages" role="log" aria-live="polite">${c.pendingAnalysis?'':snippet(c)}${exchangeLink(c)}${archivedChat()}${t.length||S.archived?.length?t.map(turnMarkup).join(''):`<div class="chatStart"><div class="welcomeIcon">${aibadge()}</div><h2>Cùng xem dòng tiền của bạn</h2><p>Bạn có thể hỏi về số đã khai, giấy tờ còn thiếu hoặc thử một giả định về dòng tiền.</p></div>`}</div>
 <div class="composer">
 <div class="inputBox"><textarea rows="1" maxlength="450" autocomplete="off" id="question" aria-label="Hỏi trợ lý" placeholder="${t.length?'Hỏi tiếp hoặc đổi một giả định…':'Nhập câu hỏi về hồ sơ đang mở…'}"></textarea><button data-a="sendChat" aria-label="Gửi câu hỏi">${ic('ArrowUp',21)}</button></div>
 <div class="chatCaption">${ic('LockKeyhole',13)} ${S.live?'Trợ lý AI · Có thể phát sinh phí · ':'Trợ lý tạm thời không khả dụng · '}Không nhập dữ liệu cá nhân</div></div></section>${chatSide(c)}</div>`
}
