
function groupSwitch(){
 return `<div role="group" class="caseScope" aria-label="Phạm vi danh mục">${[['demo','Hồ sơ tiêu biểu','ListChecks'],['all','Toàn bộ danh mục','Users']].map(([id,label,icon])=>`<button data-a="group:${id}" aria-pressed="${S.group===id}">${ic(icon,15)}${label}</button>`).join('')}</div>`
}
function hero(){
 const completed=activeCases().filter(x=>x.need!=null)
 if(!completed.length)return `<section class="sgEmpty">${ic('Info',17)}
 <span>Chưa có bản phân tích còn hiệu lực. Ước tính sơ bộ chưa được cộng vào tổng.</span>
 ${btn('picker','Chọn hồ sơ','Users','lnk','ArrowRight')}</section>`
 return `<div class="overview"><section class="card hero">${radar()}<div class="heroTitle"><span>Nhu cầu vốn từ các lượt đã lưu</span>${square('totals','Info','Cách tính nhu cầu vốn')}</div><div class="big number">${nfm(completed.reduce((s,c)=>s+c.need,0)/1e9)} <span>tỷ đồng</span></div>
 <div class="herosub">${nfm(completed.length)} / ${nfm(activeCases().length)} hồ sơ đã phân tích <span>·</span> 26 tuần, gồm đệm</div>
 <button class="heroBtn" data-a="${byCount('urgent')?'cat:urgent':activeCases().some(x=>x.cat==='intake')?'open:SME1339':'queue'}" >${ic('BellRing',16)}${byCount('urgent')?byCount('urgent')+' doanh nghiệp cần chú ý ngay':activeCases().some(x=>x.cat==='intake')?'Mở phỏng vấn hộ kinh doanh':'Hồ sơ chờ xử lý'}${ic('ArrowRight',16)}</button></section>${ring()}</div>`
}
const screeningTable=()=>S.page==='home'&&['review','watch'].includes(S.stage)
function filtered(){
 const stage=S.page==='home'&&S.stage
 const query=norm(S.q.trim())
 const arr=activeCases().filter(c=>(!stage||radarStage(c)===stage)&&
   (stage!=='review'||!S.bucket||S.bucket==='all'||radarBucket(c)===S.bucket)&&
   (S.page!=='queue'||c.waiting)&&(S.cat==='all'||c.cat===S.cat)&&
   (!query||norm(c.id+' '+c.name+' '+c.industry+' '+language.text(c.industry||'')).includes(query)))
 arr.sort(stage==='review'?radarOrder:(x,y)=>Number(y.alert)-Number(x.alert))
 if(S.sort)arr.sort(screeningTable()?(a,b)=>S.sort*(b.signal.need-a.signal.need):
   (a,b)=>Number(a.need==null)-Number(b.need==null)||S.sort*(b.need-a.need))
 return arr
}
function caseStatus(c){
 if(c.cat==='intake')return `<span class="ivFlag">${ivStatus[c.phase]}</span>`
 if(c.cat!=='pending')return dots(c.cat)
 const stage=radarStage(c)
 const label=stage==='review'&&!c.alert&&c.signal.kind!=='baseline'?'Đã xem · Chờ phân tích':
   screeningTable()&&stage==='review'&&!c.alert?(!c.signal.first?'Chỉ hụt đệm':cats[c.signal.cat][0]):radarStages[stage]
 return `<span class="sgStage ${stage}">${label}</span>`
}
function caseShortcut(c){
 if(screeningTable())return esc(c.signal.negative)+' / 26'
 if(c.cat==='intake')return '<span class="ivJump">Mở phỏng vấn '+ic('ArrowRight',15)+'</span>'
 if(c.cat!=='pending')return spark(c)
 if(!c.signal)return '<span class="ivJump">Mở chat '+ic('ArrowRight',15)+'</span>'
 return btn('signalReview:'+c.id,'Xem sàng lọc','Radar','lnk sgOpen')
}
function portfolioRow(c){
 const screen=screeningTable(),f=screen?c.signal:c
 const action=screen?'signalReview':'open'
 const week=f.first?'Tuần '+f.first:'—'
 const amount=f.need==null?'—':f.need?fm(f.need):'0 đồng'
 return `<tr tabindex="0" data-a="${action}:${c.id}" aria-label="${esc(c.name)} ${c.id}">
  <td><div class="row co">${logo(c)}<div><b>${esc(c.name)}</b>${c.cat!=='intake'&&['submitted','active','ready'].includes(c.phase)?` <small class="vkNew">${ivStatus[c.phase]}</small>`:''}${c.responded?' <small class="vkNew">Có phản hồi</small>':''}${c.alert?' <small class="vkNew">Vừa cập nhật</small>':''}<div class="codes">${c.id}<span>·</span><span>${esc(c.industry||(c.house?'Hộ kinh doanh':'Doanh nghiệp'))}</span></div></div></div></td>
  <td class="riskColumn">${caseStatus(c)}</td><td class="timecol">${week}</td>
  <td class="amount">${amount}<span class="mstatus mobileOnly">${f.first?week:''}</span></td>
  <td class="sparkcol">${caseShortcut(c)}</td><td>${ic('ChevronRight',18)}</td></tr>`
}
function tableContents(){
 const arr=filtered(),total=arr.length,per=10,pgs=Math.ceil(total/per)
 const offset=per*(S.pg-1), chunk=arr.slice(offset,offset+per)
 return `<table class="portfolio"><thead><tr><th>Doanh nghiệp</th><th class="riskColumn">${screeningTable()?'Tín hiệu sơ bộ':'Trạng thái / Rủi ro'}</th><th class="timecol">Tuần âm đầu</th><th class="amount"><button data-a="sort">${screeningTable()?'Nhu cầu sơ bộ':'Nhu cầu đã lưu'} ${ic(S.sort===0?'ArrowUpDown':S.sort>0?'ArrowDown':'ArrowUp',14)}</button></th><th class="sparkcol">${screeningTable()?'Số tuần âm':'Dòng tiền 26 tuần'}</th><th></th></tr></thead>
 <tbody>${chunk.map(portfolioRow).join('')}</tbody></table>
 ${total?'':`<div class="empty">${ic('Search',23)}${S.page==='queue'&&!cases.some(c=>c.waiting)?'Chưa có hồ sơ nào cần xử lý.':'Không tìm thấy doanh nghiệp phù hợp.'}${S.group==='demo'&&S.page!=='queue'?btn('group:all','Mở toàn bộ danh mục','','lnk'):btn('reset','Xem lại danh mục','','lnk')}</div>`}
 <div class="between pager"><span>${total?`${offset+1}–${offset+chunk.length} trong ${total} doanh nghiệp`:'0 kết quả'}</span><div class="row">${pgs>1?`<button class="sq" aria-label="Trang trước" data-a="pg:${S.pg-1}" ${S.pg===1?'disabled':''}>${ic('ChevronLeft',15)}</button>${pageNums(pgs)}<button class="sq" aria-label="Trang sau" data-a="pg:${S.pg+1}" ${S.pg===pgs?'disabled':''}>${ic('ChevronRight',15)}</button>`:''}</div></div>`
}
function home(){
 const isHome=S.page==='home', queue=S.page==='queue'
 const subtitle=queue?'Chọn hồ sơ cần xử lý trong nhóm đang xem.':S.group==='demo'?(cases.length===4?'Chọn doanh nghiệp để phân tích dòng tiền và phương án vốn.':cases.length+' hồ sơ demo trong phạm vi được phép.'):(isHome?'Theo dõi dòng tiền và ưu tiên doanh nghiệp cần hỗ trợ.':nfm(cases.length)+' doanh nghiệp trong phạm vi được phép.')
 const stage=isHome&&S.stage
 return `<div class="between pagehead scopeHead"><div><h1>${isHome?'Radar vốn lưu động':names[S.page]}</h1>${isHome?'':'<p>'+subtitle+'</p>'}</div><div class="row actions">${groupSwitch()}${btn('export','Xuất báo cáo','Download','btn primary')}</div></div>
 ${isHome?radarOverview():''}${stage?'':radarChanges()}${isHome&&(!stage||stage==='saved')?hero():''}
 <section class="card tbl"><div class="between tableTools"><div class="row"><h2>${stage?radarStages[stage]:queue?'Hồ sơ cần xử lý':S.group==='demo'?'Tình huống phân tích':'Danh mục doanh nghiệp'}</h2><span class="badge" id="count" role="status">${filtered().length}</span>${stage?square('signalStage:'+stage,'X','Xóa lọc'):`<span class="aliasLabel">${ic("EyeOff",13)} Tên minh họa</span>`}</div><div class="row toolBtns"><label class="search">${ic('Search',17)}<input type="search" id="search" placeholder="Tìm tên, mã SME..." aria-label="Tìm doanh nghiệp"></label>
 ${btn('filter',S.cat==='all'?'Bộ lọc':cats[S.cat][0],'SlidersHorizontal','btn '+(S.cat==='all'?'':'selected'))}${S.cat==='all'?'':square('cat:all','X','Xóa lọc')}</div></div>
 ${radarFilters(stage)}
 ${screeningTable()?'<p class="sgExplain">Ước tính 26 tuần (VND), gồm đệm. Chưa phải đề xuất vay.</p>':''}
 <div id="tableBody">${tableContents()}</div></section>`
}

function chatSide(c){
 if(c.pendingAnalysis)return `<aside class="card pad"><h2>${esc(c.name)}</h2>${item('Tiền sẵn có',cash(c.open))}
 <p>Trợ lý chỉ kiểm tra khi bạn gửi câu hỏi.</p>${btn('docs','Mở hồ sơ','Sparkles','btn full')}</aside>`
 const peak=Math.max(...c.cash.map(Math.abs),1)
 const bars=c.cash.map((v,j)=>`<button data-a="barWeek:${j+1}" title="Tuần ${j+1} · ${cashLabel(v)}" aria-label="Hỏi số dư tuần ${j+1}"><i class="${v<0?'below':''}" style="height:${Math.max(2,46*Math.abs(v)/peak)}%"></i></button>`).join('')
 return `<aside class="chatSide stack"><div class="chatProfile card">${row(`<div class="row">${logo(c)}<div><b>${esc(c.name)}</b><small>${c.id} · Tên minh họa</small></div></div>`,'')}
 <div class="balanceBox">Cần chuẩn bị gồm dự phòng<h2>${cashLabel(c.need)}</h2><div class="chatBars">${bars}</div>${row('<span>Tuần 1</span>','<span>Tuần 26</span>','small')}</div>
 ${askTable([['Số dư thấp nhất',fm(Math.min(...c.cash)),c.first?'bad':'good'],['Thời gian thiếu',c.negative+' tuần'],['Mức đệm',fm(c.buffer)]])}
 ${btn('detail','Xem dòng tiền','ChartSpline','btn full','ArrowRight')}</div>
 <div class="card pad chatLinks"><h3>Hồ sơ của bạn</h3>
 ${btn('docs','Giấy tờ của tôi','FileText','', 'ChevronRight')+(c.sent?btn('myadvice','Bản tư vấn đã gửi','FileCheck2','','ChevronRight'):'')}
 ${btn('privacy','Quyền dữ liệu','ShieldCheck','','ChevronRight')}</div></aside>`
}
