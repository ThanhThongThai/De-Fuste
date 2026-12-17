const $=q=>document.querySelector(q), $$=q=>[...document.querySelectorAll(q)]
const cats={pending:['Chưa phân tích','#86a49e','Chưa có lượt còn hiệu lực'],urgent:['Khẩn cấp','#f37c62','Bắt đầu âm ở tuần 1'],soon:['Sắp thiếu vốn','#efb044','Bắt đầu âm ở tuần 2–4 và có hồi phục'],loss:['Rủi ro cơ cấu','#9d81d8','Không hồi phục, biên gộp thấp hơn tỷ lệ chi phí vận hành'],stable:['Ổn định','#14a47c','Dự báo không âm và đủ đệm']}
const documentsList={dk_hkd:'Giấy đăng ký hộ kinh doanh',dk_kd:'Giấy đăng ký doanh nghiệp',uy_quyen_cic:'Giấy ủy quyền tra cứu CIC',sao_ke:'Sao kê 12 tháng',to_khai_thue:'Tờ khai thuế 12 tháng',bctc:'Báo cáo tài chính'}
function ic(id,w=18){return `<svg width="${w}" height="${w}" class="icon" viewBox="0 0 24 24" aria-hidden="true">${icons[id]||''}</svg>`}
function brand(){return `<button class="brand" data-a="home" aria-label="De Fuste"><svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 44 44" width="38" height="38" aria-hidden="true"><rect width="44" height="44" rx="13" fill="#005845"/><path d="M10 9h11a13 13 0 1 1 0 26H10v-6h11a7 7 0 1 0 0-14H10Z" fill="#d6ff99"/><path d="M10 19h15l-3 6H10Z" fill="#70e0b5"/></svg><span>De Fuste</span></button>`}
function btn(a,label,icon='',cl='btn',tail=''){return `<button data-a="${a}" class="${cl}">${icon?ic(icon,17):''}${label}${tail?ic(tail,16):''}</button>`}
const square=(a,i,t,cl='plain')=>`<button class="${cl}" data-a="${a}" title="${t}" aria-label="${t}">${ic(i,19)}</button>`
const dots=(cat,label=cats[cat][0])=>`<span class="pill ${cat}"><i class="dot"></i>${label}</span>`
const row=(a,b,cl='')=>`<div class="between ${cl}">${a}${b}</div>`
const current=()=>S.c
const isCustomer=()=>S.role==="sme"
const nfm=(value,digits=3)=>Number(value).toLocaleString('vi-VN',{maximumFractionDigits:digits})
const fm=(v,d=3)=>!v?'0 đ':Math.abs(v)>=1e9?nfm(v/1e9,d)+' tỷ':nfm(v/1e6,Math.min(2,d))+' triệu'
const fmtDate=t=>t?t.split('-').reverse().join('/'):'—'
const when=(w,end=false)=>new Date(Date.UTC(2026,11,3+(w-1)*7+(end?6:0))).toISOString().slice(0,10)
function logo(c,small=false) {
 const pal=[['#ffecdc','#bb642a'],['#e9efff','#4567c5'],['#ddf3eb','#0b8d6e'],['#f0eaff','#7952c1'],['#e6f4f8','#277590'],['#fae7ef','#b84279']][Number(c.id.slice(3))%6]
 const designs=['<path d="M1 18 10 3h5L6 18Zm8 0L16.5 6l2.8 4.7-4.5 7.3Zm8 0 3.6-6 3.5 6Z"/>','<path d="m12 1 10 5.8-4.4 2.6L12 6.2l-5.6 3.2L2 6.8zm-10 8 4.5 2.6V18L2 15.5zm20 0v6.5L12 22l-3.8-2.2V13l3.8 2.2 5.5-3.3Z"/><circle cx="12" cy="10.8" r="2.4"/>','<path d="M11 3C4 3 1 7 2 14c7 0 10-4 9-11zm11 1C14 4 9 11 12 21 18 21 23 15 22 4zM8 16l-6 1 8 5z"/>','<path d="m2 17 5-10h5L7 17zM9 17l5-10h5l-5 10zM16 17l4-8 3 5-2 3Z"/>','<path d="M12 1 22 6 12 11 2 6Zm10 8v8L12 23v-9zM2 9l8 5v8l-8-5Z"/>','<path d="M3 3h8v8H3zm10 0h8v8h-8zM3 13h8v8H3zm10 0h8v8h-8z"/>']
 return `<span class="companyLogo" style="background:${pal[0]};color:${pal[1]};${small?'width:31px;height:31px':''}"><svg viewBox="0 0 24 24" width="${small?19:23}" height="${small?19:23}" fill="currentColor">${designs[Number(c.id.slice(3))%6]}</svg></span>`
}
function radar(){
 const blips=[[134,129,5,'#d6ff83'],[74,67,4,'#d6ff83'],[223,79,5,'#d6ff83'],[244,194,5,'#ffb16f'],[164,198,3,'#e7ffa7'],[118,170,3,'#a5efd2'],[305,99,3.5,'#9af5cf'],[35,154,3,'#97e4ad'],[219,20,3,'#a7efd0']]
 const cr=(x,y,r,attr)=>`<circle cx="${x}" cy="${y}" r="${r}" ${attr}/>`
 let details=''
 for(let i=0;i<72;i++){
 const a=i*2*Math.PI/72
 details+=`<path d="M${172+121*Math.sin(a)} ${126+121*Math.cos(a)} l${(i%3?3:7)*Math.sin(a)} ${(i%3?3:7)*Math.cos(a)}" stroke="#9cf1cf" stroke-opacity=".38" />`
 }
 return `<div class="radar" aria-hidden="true"><div class="sweep"></div><svg viewBox="0 0 344 252"><defs>
 <pattern id="grid" width="14" height="14" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r=".8" fill="#a6ffcf" opacity=".28"/></pattern>
 <radialGradient id="dotgrad"><stop stop-color="white" stop-opacity=".38"/><stop offset="1" stop-color="#95ffcf" stop-opacity="0"/></radialGradient>
 </defs><rect width="344" height="252" fill="url(#grid)"/>
 ${[35,72,111,149,186].map(r=>cr(172,126,r,`fill="none" stroke="#a9ffcf" stroke-opacity="${r>120?.19:.37}" stroke-width="1"`)).join('')}
 ${[0,45,90,135].map(a=>`<path d="M-14 126H358" transform="rotate(${a} 172 126)" stroke="#b8fad2" stroke-opacity=".21" stroke-dasharray="3 5"/>`).join('')}
 ${details}
 <path d="M172 126 277.6 44.5" stroke="#ceff94" stroke-width="1.6"/>
 ${cr(172,126,12,'fill="#a4ffd0" fill-opacity=".24"')+cr(172,126,5,'fill="#d9ff8e"')}
 ${blips.map(([x,y,r,k])=>cr(x,y,r*3.3,`fill="url(#dotgrad)"`)+cr(x,y,r*2,`fill="${k}" fill-opacity=".14" stroke="${k}" stroke-opacity=".52"`)+cr(x,y,r,`fill="${k}"`)).join('')}</svg></div>`
}
function ring(){
 let d=0;const types=['soon','stable','urgent','loss'],rated=activeCases().filter(c=>c.need!=null).length
 const count=k=>activeCases().filter(e=>e.cat===k).length
 return `<section class="card distribution"><div class="between"><h2>Phân loại rủi ro</h2>${square('distribution','Info','Xem quy tắc phân loại')}</div><div class="ringbody">
 <div class="ring"><svg viewBox="0 0 136 136"><circle cx="68" cy="68" r="57" fill="none" stroke="#edf3f1" stroke-width="15"/>${types.map(k=>{
 const frac=count(k)/Math.max(1,rated)*100
 const v=`<circle cx="68" cy="68" r="57" fill="none" stroke="${cats[k][1]}" stroke-width="15" stroke-dasharray="${Math.max(0,frac-1.2)} 100" stroke-dashoffset="${-d}" pathLength="100" transform="rotate(-90 68 68)" data-a="cat:${k}" />`
 d+=frac;return v}).join('')}</svg><div><b>${rated}</b><span>Đã phân loại</span></div></div>
 <div class="legend">${['urgent','soon','loss','stable'].map(k=>`<button class="between" data-a="cat:${k}"><span class="row"><i class="dot" style="background:${cats[k][1]}"></i>${cats[k][0]}</span><b>${count(k)}</b></button>`).join('')}</div>
 </div></section>`
}
const byCount=k=>activeCases().filter(c=>c.cat===k).length
function spark(c){
 const col={urgent:'#ef805e',soon:'#159a7f',stable:'#159a7f',loss:'#a482d1'}[c.cat], a=c.cash, min=Math.min(...a),max=Math.max(...a)
 const d=a.map((v,j)=>(j?'L':'M')+(2+j*4.28).toFixed(2)+' '+(3+25*(max-v)/(max-min||1)).toFixed(1)).join(' ')
 return `<svg viewBox="0 0 112 34" width="110" height="34" aria-label="${c.negative} tuần âm"><defs><linearGradient id="s${c.id}" x2="0" y2="1"><stop stop-color="${col}" stop-opacity=".18"/><stop offset="1" stop-color="${col}" stop-opacity="0"/></linearGradient></defs><path d="${d} V34H2Z" fill="url(#s${c.id})"/><path d="${d}" fill="none" stroke="${col}" stroke-width="1.75" stroke-linejoin="round" stroke-linecap="round"/></svg>`
}
const norm=s=>s.normalize('NFD').replace(/\p{M}/gu,'').toLowerCase().replaceAll('đ','d')
function infohead(c,action){
 return `<div class="pagehead between"><div class="row titleCo">${logo(c)}<div><h1>${esc(c.name)}</h1><div class="sub">${c.id} <span>·</span> ${c.house?'Hộ kinh doanh':escapeMsg(c.industry)} <span>·</span> ${c.scope==='thi_truong'?'Thị trường':'Chỉ VPBank'}</div></div></div><div class="row actions">${action}</div></div>`
}
function chart(c,clientView=false){
 const {a,min}=metrics(c),L=clientView?26:S.horizon
 const scale=c.need>850e6||Math.max(...a.map(Math.abs))>1500e6?1e9:1e6
 const unit=scale===1e6?'triệu':'tỷ'
 const W=704,H=263,l=50,top=17,end=W-22,bot=H-35
 const baseline=c.cash.slice(0,L).map(v=>v/scale),va=a.slice(0,L).map(v=>v/scale)
 const upper=Math.max(...baseline,...va,c.buffer/scale),lower=Math.min(0,...va)
 const step=[.05,.1,.2,.25,.5,1,2,3,4,5,10,20,50,100,150,200,250,500,750,1000].find(t=>t>=(upper-lower)/5.5)||2000
 const hi=Math.ceil(upper/step)*step,lo=Math.floor(lower/step)*step
 const X=j=>l+(end-l)*j/(L-1),Y=v=>top+(bot-top)*(hi-v)/(hi-lo)
 let grid=''
 for(let k=lo;k<hi+.0001;k+=step){
 let n=Math.abs(k)<.0001?0:k
 grid+=`<path d="M${l} ${Y(k)}H${end}" stroke="${n===0?'#afbfbd':'#e4ebe9'}" stroke-dasharray="${n===0?'':'4 4'}" /><text x="${l-10}" y="${Y(k)+4}" text-anchor="end">${nfm(n,2)}</text>`
 }
 const linepath=vs=>vs.map((v,j)=>(j?'L':'M')+X(j).toFixed(1)+' '+Y(v).toFixed(1)).join(' ')
 const path=linepath(va)
 const wk=va.indexOf(Math.min(...va))
 const loX=X(wk),lowY=Y(va[wk]), marker=c.first?`${nfm(va[wk],scale===1e6?1:3)} ${unit}`:''
 const mw=marker.length*7+20,mx=Math.max(l,Math.min(end-mw,loX-mw/2)),my=lowY+38<bot?lowY+10:lowY-38
 let highlight=marker?`<circle r="5" cx="${loX}" cy="${lowY}" fill="#eb735c" stroke="white" stroke-width="2"/><rect x="${mx}" y="${my}" rx="7" width="${mw}" height="26" fill="#ffebe6"/><text style="fill:#b74430;font-weight:680" x="${mx+mw/2}" y="${my+17}" text-anchor="middle">${marker}</text>`:''
 let opts=clientView?'':`<div class="segments">${[13,26].map(k=>btn('horizon:'+k,k+' tuần','',L===k?'on':'')).join('')}</div>`
 return `<div class="card pad chartcard">
 ${row(`<div><h2>Dự báo dòng tiền</h2><div class="small muted chartdate">03/12/2026 – ${fmtDate(when(L,true))} &nbsp; / &nbsp; ${unit==='triệu'?'Triệu':'Tỷ'} đồng</div></div>`,opts)}
 <div class="plotkeys"><span><i></i>${S.scenario!=='base'?'Sau mô phỏng':'Số dư cuối tuần'}</span><span><i class="buffer"></i>Đệm an toàn</span>${S.scenario!=='base'?'<span><i class="basekey"></i>Dự báo gốc</span>':'<span><i class="shortfall"></i>Vùng thiếu hụt</span>'}</div>
 <div class="chartregion" data-length="${L}"><svg viewBox="0 0 ${W} ${H}" role="img" aria-label="Biểu đồ số dư cuối tuần. Thấp nhất ${fm(Math.min(...a.slice(0,L)))} đồng.">
 <defs>
 <linearGradient id="pos" x2="0" y2="1"><stop stop-color="#23be97" stop-opacity=".24"/><stop offset="1" stop-color="#23be97" stop-opacity=".03"/></linearGradient>
 <linearGradient id="neg" x2="0" y2="1"><stop stop-color="#ff8767" stop-opacity=".05"/><stop offset="1" stop-color="#ff8767" stop-opacity=".27"/></linearGradient>
 <clipPath id="toparea"><rect x="0" y="0" width="${W}" height="${Y(0)}"/></clipPath>
 <clipPath id="lowarea"><rect y="${Y(0)}" width="${W}" height="${H}"/></clipPath>
 </defs>${grid}
 ${[0,1].map((k)=>`<g clip-path="url(#${k?'low':'top'}area)"><path d="${path} L${end} ${Y(0)}H${l}Z" fill="url(#${k?'neg':'pos'})"/><path d="${path}" fill="none" stroke="${k?'#ef785b':'#008269'}" stroke-linejoin="round" stroke-width="2.65"/></g>`).join('')}
 ${S.scenario!=='base'?`<path d="${linepath(baseline)}" stroke="#8295a0" stroke-width="2" fill="none" stroke-dasharray="5 4"/>`:''}
 <path d="M${l} ${Y(c.buffer/scale)}H${end}" stroke="#c99a30" stroke-width="1.5" stroke-dasharray="6 5"/>
 ${Array.from({length:L},(_,j)=>j===0||j===L-1||((j+1)%(L===13?2:3)===0&&j<L-2)?`<text x="${X(j)}" y="${bot+24}" text-anchor="middle">T${j+1}</text>`:'').join('')}${highlight}
 <circle r="4" cx="${end}" cy="${Y(va[L-1])}" fill="${va[L-1]<0?'#ef785b':'#008269'}" stroke="white" stroke-width="1.5"/>
 </svg><div class="tipline" hidden></div><div class="tip" hidden></div></div>
 ${clientView?`<div class="footnote">${ic('Info',15)}Dự báo theo tuần, chưa tính phương án tài trợ mới.</div>`:`<div class="scenarioBox">${c.back?`<div class="between"><h3>Thử kịch bản</h3>${btn('resetScenario','Đặt lại','RefreshCcw','lnk')}</div><div class="scenes">${[['base','Dự báo gốc'],['delay','Thu trễ 2 tuần'],['short','Chỉ thu 70%']].map(([x,z])=>btn('scenario:'+x,z,'','btn'+(S.scenario===x?' select':''))).join('')}</div><p class="muted small">${c.invoice?'Thử trên hóa đơn đã đối chiếu với công nợ.':`Thử trên tổng thu tuần ${c.back}. Đây là giả định, chưa xác định hóa đơn cụ thể.`}</p>`:`${ic('Info')} ${c.first?'Chưa xác định tuần phục hồi trong 26 tuần.':'Dự báo không có tuần âm.'}`}</div>`}
 </div>`
}
function headMetrics(c){
 let {min,n,first,need}=metrics(c)
 return `<div class="card figures">${[
 ['CalendarDays','Bắt đầu thiếu',first?'Tuần '+first:'Không âm',first?`${fmtDate(when(first)).slice(0,5)} – ${fmtDate(when(first,true))}`:'Trong 26 tuần'],
 ['ArrowDownRight','Thiếu hụt lớn nhất',first?fm(-min):'0 đồng',`Số dư thấp nhất ở tuần ${values(c).indexOf(min)+1}`],
 ['Clock3','Thời gian thiếu',n+' tuần',`Trong kỳ dự báo 26 tuần`],
 ['Wallet','Nhu cầu vốn',need?fm(need):'0 đồng',`Mức đệm ${fm(c.buffer,1)}`]
 ].map(([ico,k,v,d])=>`<button class="fig" data-a="evidence"><span class="figtop">${ic(ico,17)}${k}</span><b class="number">${v}</b><span class="muted small">${d}</span></button>`).join('')}</div>`
}
function aibadge(){return `<div class="aibadge"><svg viewBox="0 0 40 40" width="34" height="34"><path d="M18 4C20 15 23 19 34 21Q21 23 18 37Q15 23 2 21Q16 18 18 4" fill="#0b8b6c"/><path d="M31 1Q32 8 39 9Q32 10 31 17Q30 10 23 9Q30 8 31 1" fill="#63bd60"/></svg></div>`}
function capitalArt(){
 let lines=''
 for(let i=-13;i<=13;i++)lines+=`<path d="M${i*41-40} 0l470 240M${i*41+490} 0  ${i*41+20} 240" />`
 const tiles=[['#158270','#035142','#52c198'],['#36c998','#008770','#91fab0'],['#defc88','#69d786','#e9ffcb']]
 return `<svg class="capitalArt" viewBox="0 0 490 240" aria-hidden="true"><defs>
 ${tiles.map(([a,b],i)=>`<linearGradient id="tile${i}" x1="0" x2="1" y1="1" y2="0"><stop stop-color="${b}"/><stop offset=".68" stop-color="${a}"/><stop offset="1" stop-color="${a}" stop-opacity=".65"/></linearGradient>`).join('')}
 <linearGradient id="edge"><stop stop-color="#039577"/><stop offset=".495" stop-color="#bfffac"/><stop offset=".52" stop-color="#50c788"/><stop offset=".9" stop-color="#13865b"/><stop offset="1" stop-color="#beffbe"/></linearGradient>
 <radialGradient id="aura"><stop stop-color="#c9ff7c" stop-opacity=".45"/><stop offset="1" stop-color="#10d395" stop-opacity="0"/></radialGradient>
 </defs>
 <g stroke="#b9ffcf" stroke-width=".7" opacity=".2">${lines}</g>
 <ellipse fill="url(#aura)" cx="260" cy="125" rx="213" ry="128"/>
 <g fill="none" stroke="#bbfcd6" stroke-opacity=".56" stroke-dasharray="3 6"><path d="M41 75 254 183 428 95V12M113 42v112L263 230l110-56V67M391 38v105L212 234"/></g>
 ${tiles.map(([a,b,k],i)=>`<g transform="translate(258 ${166-45*i})">
 <path d="M-120 -1v10q0 5 9 10l93 47q18 9 36 0l93-47q9-5 9-10V-1Z" fill="url(#edge)" opacity="${.62+i*.15}"/>
 <path d="M-111 -9Q-129 0-111 9l93 47q18 9 36 0l93-47q18-9 0-18L18-56Q0-65-18-56Z" fill="url(#tile${i})" stroke="${k}" stroke-width="1.45" />
 <path d="M-96 -6Q-108 0-96 6l82 41q14 7 28 0L96 6q12-6 0-12L14-47Q0-54-14-47Z" fill="none" stroke="${k}" stroke-opacity=".6"/>
 </g>`).join('')}
 <g transform="matrix(1 .5 -1 .5 258 76)" fill="none" stroke="#006e4d" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"><path d="M-37 21-12-4 4 10 35-21m-26 0h26V5"/></g>
 ${[[113,42],[428,95],[373,174],[63,175],[391,38]].map(([x,y],i)=>`<circle cx="${x}" cy="${y}" r="${i%2?8:6}" fill="#bcf86e" fill-opacity=".2"/><circle cx="${x}" cy="${y}" r="3.5" fill="#dbff95"/>`).join('')}</svg>`
}
let toastTimer
function toast(msg){const box=$('#toast');box.innerText=msg;box.classList.add('show');clearTimeout(toastTimer);toastTimer=setTimeout(()=>box.classList.remove('show'),3200)}
function closePanel(){let modal=$('#overlay dialog');if(modal){modal.close();modal.remove()}}
function show(title,body,actions=''){
 closePanel()
 $('#overlay').innerHTML=`<dialog aria-labelledby="ptitle"><div class="dialogHead between"><h2 id="ptitle">${title}</h2>${square('close','X','Đóng')}</div><div class="inside">${body}</div>${actions?`<div class="dialogFoot">${actions}</div>`:''}</dialog>`
 const modal=$('#overlay dialog')
 modal.addEventListener('close',()=>modal.remove())
 modal.showModal()
}
const item=(k,b,desc='')=>`<div class="item">${row(`<b>${k}</b>`,`<strong>${b}</strong>`)}${desc?`<p>${desc}</p>`:''}</div>`
const note=(v,cl='')=>`<div class="note ${cl}">${ic('Info',16)}<span>${v}</span></div>`
const pickrow=(a,i,t,d,sel=false)=>`<button class="choose" data-a="${a}">${i}<span><b>${t}</b><small>${d}</small></span>${ic(sel?'Check':'ChevronRight',17)}</button>`
const escapeMsg=s=>String(s).replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]))
