const demoTitles={SME0009:'So sánh nguồn vốn',SME1091:'Tối ưu vốn tại VPBank',SME0007:'Phục hồi kinh doanh',SME1339:'Phỏng vấn hộ kinh doanh'}
function groupSwitch(){
 return `<div role="group" class="caseScope" aria-label="Phạm vi danh mục">${[['demo','Hồ sơ demo','ListChecks'],['all','Toàn bộ danh mục','Users']].map(([id,label,icon])=>`<button data-a="group:${id}" aria-pressed="${S.group===id}">${ic(icon,15)}${label}</button>`).join('')}</div>`
}
function hero(){
 const completed=activeCases().filter(x=>x.need!=null)
 if(!completed.length)return `<div class="overview"><section class="card hero">${radar()}
 <div class="heroTitle">Hồ sơ trong danh mục</div><div class="big number">${nfm(activeCases().length)} <span>hồ sơ</span></div>
 <div class="herosub">Chọn doanh nghiệp để bắt đầu phân tích.</div>
 <button class="heroBtn" data-a="picker">${ic('Users',16)}Chọn hồ sơ${ic('ArrowRight',16)}</button></section>${ring()}</div>`
 return `<div class="overview"><section class="card hero">${radar()}<div class="heroTitle"><span>Nhu cầu vốn từ các lượt đã lưu</span>${square('totals','Info','Cách tính nhu cầu vốn')}</div><div class="big number">${nfm(activeCases().reduce((s,c)=>s+c.need,0)/1e9)} <span>tỷ đồng</span></div>
 <div class="herosub">${activeCases().filter(x=>x.need!=null).length} hồ sơ đã phân tích <span>·</span> 26 tuần, gồm đệm</div>
 <button class="heroBtn" data-a="${byCount('urgent')?'cat:urgent':activeCases().some(x=>x.cat==='intake')?'open:SME1339':'queue'}" >${ic('BellRing',16)}${byCount('urgent')?byCount('urgent')+' doanh nghiệp cần chú ý ngay':activeCases().some(x=>x.cat==='intake')?'Mở phỏng vấn hộ kinh doanh':'Hồ sơ chờ xử lý'}${ic('ArrowRight',16)}</button></section>${ring()}</div>`
}
function filtered(){
 let arr=activeCases().slice().sort((x,y)=>Number(y.alert)-Number(x.alert)).filter(c=>(S.page!=='queue'||c.waiting)&&(S.cat==='all'||c.cat===S.cat)&&norm(c.id+' '+c.name+' '+c.industry).includes(norm(S.q.trim())))
 if(S.sort)arr.sort((a,b)=>Number(a.need==null)-Number(b.need==null)||S.sort*(b.need-a.need))
 return arr
}
function tableContents(){
 const arr=filtered(),total=arr.length,per=10,pgs=Math.ceil(total/per)
 const offset=per*(S.pg-1), chunk=arr.slice(offset,offset+per)
 return `<table class="portfolio"><thead><tr><th>Doanh nghiệp</th><th class="riskColumn">Mức độ</th><th class="timecol">Bắt đầu thiếu</th><th class="amount"><button data-a="sort">Nhu cầu vốn ${ic(S.sort===0?'ArrowUpDown':S.sort>0?'ArrowDown':'ArrowUp',14)}</button></th><th class="sparkcol">Dòng tiền 26 tuần</th><th></th></tr></thead>
 <tbody>${chunk.map(c=>`<tr tabindex="0" data-a="open:${c.id}" aria-label="${c.name} ${c.id}"><td><div class="row co">${logo(c)}<div><b>${c.name}${c.cat!=='intake'&&['submitted','active','ready'].includes(c.phase)?` <small class="vkNew">${ivStatus[c.phase]}</small>`:''}${c.responded?' <small class="vkNew">Có phản hồi</small>':''}${c.alert?' <small class="vkNew">Vừa cập nhật</small>':''}</b><div class="codes">${c.id}<span>·</span><span>${S.group==='demo'?esc(demoTitles[c.id]||c.industry):c.house?'Hộ kinh doanh':esc(c.industry)}</span></div></div></div></td>
 <td class="riskColumn">${c.cat==='intake'?`<span class="ivFlag">${ivStatus[c.phase]}</span>`:dots(c.cat)}</td><td class="timecol">${c.first?`Tuần ${c.first}`:'—'}</td><td class="amount">${c.need==null?'—':c.need?fm(c.need):'0 đồng'}<span class="mstatus mobileOnly">${c.need==null?(c.cat==='pending'?'Chưa phân tích':ivStatus[c.phase]):c.first?'Tuần '+c.first:'Ổn định'}</span></td><td class="sparkcol">${c.cat==='intake'?'<span class="ivJump">Mở phỏng vấn '+ic('ArrowRight',15)+'</span>':c.cat==='pending'?'<span class="ivJump">Mở hồ sơ '+ic('ArrowRight',15)+'</span>':spark(c)}</td><td>${ic('ChevronRight',18)}</td></tr>`).join('')}</tbody></table>
 ${total?'':`<div class="empty">${ic('Search',23)}${S.page==='queue'&&!cases.some(c=>c.waiting)?'Chưa có hồ sơ nào cần xử lý.':'Không tìm thấy doanh nghiệp phù hợp.'}${S.group==='demo'&&S.page!=='queue'?btn('group:all','Mở toàn bộ danh mục','','lnk'):btn('reset','Xem lại danh mục','','lnk')}</div>`}
 <div class="between pager"><span>${total?`${offset+1}–${offset+chunk.length} trong ${total} doanh nghiệp`:'0 kết quả'}</span><div class="row">${pgs>1?`<button class="sq" aria-label="Trang trước" data-a="pg:${S.pg-1}" ${S.pg===1?'disabled':''}>${ic('ChevronLeft',15)}</button>${pageNums(pgs)}<button class="sq" aria-label="Trang sau" data-a="pg:${S.pg+1}" ${S.pg===pgs?'disabled':''}>${ic('ChevronRight',15)}</button>`:''}</div></div>`
}
function home(){
 const isHome=S.page==='home', queue=S.page==='queue'
 const subtitle=queue?'Chọn hồ sơ cần xử lý trong nhóm đang xem.':S.group==='demo'?(cases.length===4?'Chọn doanh nghiệp để phân tích dòng tiền và phương án vốn.':cases.length+' hồ sơ demo trong phạm vi được phép.'):(isHome?'Theo dõi dòng tiền và ưu tiên doanh nghiệp cần hỗ trợ.':nfm(cases.length)+' doanh nghiệp trong phạm vi được phép.')
 return `<div class="between pagehead scopeHead"><div><h1>${isHome?'Radar vốn lưu động':names[S.page]}</h1><p>${subtitle}</p></div><div class="row actions">${groupSwitch()}${btn('export','Xuất báo cáo','Download','btn primary')}</div></div>
 ${radarChanges()}${isHome?hero():''}
 <section class="card tbl"><div class="between tableTools"><div class="row"><h2>${queue?'Hồ sơ cần xử lý':S.group==='demo'?'Tình huống phân tích':'Danh mục doanh nghiệp'}</h2><span class="badge" id="count">${filtered().length}</span><span class="aliasLabel">${ic("EyeOff",13)} Tên minh họa</span></div><div class="row toolBtns"><label class="search">${ic('Search',17)}<input type="search" id="search" placeholder="Tìm tên, mã SME..." aria-label="Tìm doanh nghiệp"></label>
 ${btn('filter',S.cat==='all'?'Bộ lọc':cats[S.cat][0],'SlidersHorizontal','btn '+(S.cat==='all'?'':'selected'))}${S.cat==='all'?'':square('cat:all','X','Xóa lọc')}</div></div>
 <div id="tableBody">${tableContents()}</div></section>`
}

function chatSide(c,cl){
 if(c.pendingAnalysis)return `<aside class="card pad"><h2>${esc(c.name)}</h2>${item('Tiền sẵn có',cash(c.open))}
 <p>Trợ lý chỉ kiểm tra khi bạn gửi câu hỏi.</p>${btn(cl?'docs':'lab',cl?'Mở hồ sơ':'Mở phân tích','Sparkles','btn full')}</aside>`
 const peak=Math.max(...c.cash.map(Math.abs),1)
 const bars=c.cash.map((v,j)=>`<button data-a="barWeek:${j+1}" title="Tuần ${j+1} · ${cashLabel(v)}" aria-label="Hỏi số dư tuần ${j+1}"><i class="${v<0?'below':''}" style="height:${Math.max(2,46*Math.abs(v)/peak)}%"></i></button>`).join('')
 return `<aside class="chatSide stack"><div class="chatProfile card">${row(`<div class="row">${logo(c)}<div><b>${c.name}</b><small>${c.id} · Tên minh họa</small></div></div>`,cl?'':square('picker','ChevronsUpDown','Đổi hồ sơ'))}
 <div class="balanceBox">${cl?'Cần chuẩn bị gồm dự phòng':'Nhu cầu vốn dự kiến'}<h2>${cashLabel(c.need)}</h2><div class="chatBars">${bars}</div>${row('<span>Tuần 1</span>','<span>Tuần 26</span>','small')}</div>
 ${askTable([['Số dư thấp nhất',fm(Math.min(...c.cash)),c.first?'bad':'good'],['Thời gian thiếu',c.negative+' tuần'],['Mức đệm',fm(c.buffer)]])}
 ${btn(cl?'detail':'detail','Xem dòng tiền','ChartSpline','btn full','ArrowRight')}</div>
 <div class="card pad chatLinks"><h3>${cl?'Hồ sơ của bạn':'Tra cứu nhanh'}</h3>
 ${cl?btn('docs','Giấy tờ của tôi','FileText','', 'ChevronRight')+(c.sent?btn('myadvice','Bản tư vấn đã gửi','FileCheck2','','ChevronRight'):''):btn('evidence','Nguồn số liệu','ScanSearch','','ChevronRight')+btn('plans','Phương án vốn','Layers','','ChevronRight')+btn('docs','Hồ sơ & chứng từ','FileCheck2','','ChevronRight')}
 ${btn('privacy','Quyền dữ liệu','ShieldCheck','','ChevronRight')}</div></aside>`
}
