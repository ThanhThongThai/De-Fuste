// Local test ledger. Never switch the active case while composing a batch.
async function openRadarBatch(){
 if(isCustomer()||!S.batchEnabled||loading)return
 const session=S,group=S.group
 const en=language.code==='en',t=(vi,english)=>en?english:vi
 const names=await api(groupPath('radar/batch'))
 if(S!==session||S.group!==group||S.page!=='home')return
 const ledger=new Map(names.map(c=>[c.id,c]))
 if(!names.length)return toast(t('Không có hồ sơ phù hợp.','No eligible cases.'))
 const label=t('Thử nhiều doanh nghiệp','Test multiple SMEs')
 show(label,'<div id="batchBody" translate="no"></div><p id="batchError" role="alert" translate="no"></p>','<div id="batchActions" translate="no"></div>')
 const modal=$('#overlay dialog'),body=$('#batchBody'),actions=$('#batchActions'),error=$('#batchError')
 modal.classList.add('batchModal')
 const active=()=>modal.isConnected&&S===session&&S.group===group
 const button=(key,text,primary=false)=>`<button type="button" data-batch="${key}" class="btn${primary?' primary':''}">${text}</button>`
 const option=(id,name,sel)=>`<option value="${esc(String(id))}"${sel?' selected':''}>${esc(name)}</option>`
 const type=k=>k==='income'?t('Thu','Inflow'):t('Chi','Outflow')
 const field=(name,what)=>`<label><span>${name}</span>${what}</label>`
 const empty=()=>({id:'',kind:'expense',index:'',week:'',amount:''})
 const money=n=>Number(n).toLocaleString(en?'en-US':'vi-VN')+(en?' VND':' đ')
 const sample=[['SME0007',7,500],['SME1091',4,300],['SME0458',7,500],['SME0009',26,50]]
  .filter(([id])=>ledger.has(id)).slice(0,3)
 let rows=[empty()],preview=null,busy=false,phase='edit',timer
 if(S.lastBatch?.expires<=Date.now())S.lastBatch=null
 const fail=(msg,input)=>{
  error.textContent=msg
  if(input){input.setAttribute('aria-invalid','true');input.setAttribute('aria-describedby','batchError');input.focus()}
 }
 const focus=selector=>modal.querySelector(selector)?.focus()
 const rowOf=el=>el.closest('[data-row]')
 const entries=r=>{
  const saved=ledger.get(r.id)?.entries||[]
  return option('',t('Thêm mới','New entry'),r.index==='')+saved.map((x,i)=>
    option(i,t('Sửa','Edit')+' #'+(i+1)+' · '+type(x.kind)+' · '+t('T','W')+x.week+' · '+x.amount,String(i)===r.index)).join('')
 }
 function formRow(r,i){
  const c=ledger.get(r.id)
  return `<fieldset data-row="${i}"><legend>${t('Dòng','Row')} ${i+1}</legend>
   ${field(t('Mã doanh nghiệp','SME ID'),`<input name="id" list="batchIds" placeholder="SME0007" autocomplete="off" value="${esc(r.id)}"><small>${esc(c?.name||'')}</small>`)}
   ${field(t('Khoản điều chỉnh','Adjustment'),`<select name="index">${entries(r)}</select>`)}
   ${field(t('Loại','Type'),`<select name="kind">${['expense','income'].map(k=>option(k,type(k),r.kind===k)).join('')}</select>`)}
   ${field(t('Tuần','Week'),`<input name="week" inputmode="numeric" value="${esc(r.week)}" placeholder="1–26">`)}
   ${field(t('Triệu đồng','Million VND'),`<input name="amount" inputmode="numeric" value="${esc(r.amount)}" placeholder="500">`)}
   <button type="button" class="lnk batchRemove" data-batch="remove" aria-label="${t('Bỏ dòng','Remove row')} ${i+1}">${t('Bỏ','Remove')}</button>
  </fieldset>`
 }
 function edit(target){
  phase='edit';preview=null;error.textContent=''
  body.innerHTML=`<p>${t('Chọn doanh nghiệp rồi thêm khoản mới hoặc sửa khoản đã nhập vào sổ thử. Tối đa 30 dòng.','Choose an SME to add a cash flow or edit an existing test entry. Up to 30 rows.')}</p>
   <datalist id="batchIds">${names.map(c=>option(c.id,c.name,false)).join('')}</datalist>
   <div id="batchRows">${rows.map(formRow).join('')}</div>
   <div class="batchBar">${rows.length<30?button('add',t('+ Thêm dòng','+ Add row')):''}
    ${sample.length>1&&!rows.some(x=>x.example)&&rows.length+sample.length-(rows.length===1&&!rows[0].id?1:0)<=30?button('sample',t('Điền ví dụ','Fill example')+' · '+sample.length+' SME'):''}
   </div>`
  actions.innerHTML=(S.lastBatch?.group===group&&S.lastBatch?.undo?button('previous',t('Đợt vừa lưu','Last batch')):'')+
    button('preview',t('Xem trước','Preview'),true)
  if(target!=null)focus('[data-row="'+target+'"] [name="id"]')
 }
 function read(){
  const list=[],edited=new Set()
  for(const [n,r] of rows.entries()){
   const el=name=>body.querySelector('[data-row="'+n+'"] [name="'+name+'"]')
   const c=ledger.get(r.id)
   if(!c)return fail(t('Chọn mã doanh nghiệp trong danh sách.','Choose an SME ID from the list.'),el('id'))
   for(const [k,max,msg] of [['week',26,t('Tuần phải là số nguyên từ 1 đến 26.','Week must be a whole number from 1 to 26.')],
     ['amount',100000,t('Nhập số nguyên từ 1 đến 100.000 triệu đồng.','Enter a whole number from 1 to 100,000 million VND.')]]){
    if(!/^[0-9]+$/.test(String(r[k]))||Number(r[k])<1||Number(r[k])>max)return fail(msg,el(k))
   }
   const index=r.index===''?null:Number(r.index)
   if(index!==null){
    const key=r.id+':'+index,prior=c.entries[index]
    if(edited.has(key))return fail(t('Khoản này đã được sửa ở dòng khác.','This entry is already being edited.'),el('index'))
    if(!prior||prior.kind===r.kind&&prior.week===Number(r.week)&&prior.amount===Number(r.amount))
     return fail(t('Cần thay đổi loại, tuần hoặc số tiền.','Change the type, week or amount.'),el('amount'))
    edited.add(key)
   }
   list.push({id:r.id,rev:c.rev,index,kind:r.kind,week:Number(r.week),amount:Number(r.amount)})
  }
  return list
 }
 function status(r,live,issue){
  const reason={
   amount:t('Chênh lệch từ 100 triệu','Change of at least VND 100m'),
   crossing:t('Đổi trạng thái thiếu vốn','Funding status changed'),
   onset:t('Đổi tuần âm đầu','First negative week changed')
  }[r.reason]
  const states={
   unchanged:r.after.need===r.before.need?t('Không gọi AI · nhu cầu và tuần âm đầu giữ nguyên','No AI · same need and first negative week'):
    t('Không gọi AI · chênh lệch dưới 100 triệu, cùng tuần âm đầu','No AI · change below VND 100m and same first negative week'),
   disabled:t('AI nền đang tắt','Background AI off'),budget:t('Không đủ lượt AI','AI budget exhausted'),
   eligible:t('Dự kiến gọi AI','AI expected')+' · '+reason,
   pending:t('Đang chờ AI','Waiting for AI'),ready:t('Đã có nhận định AI','AI review ready'),
   unavailable:language.text(reviewIssue(issue)),stale:t('Hồ sơ đã thay đổi','Case updated')
  }
  return states[live||r.status]
 }
 function updateStatuses(){
  if(!active()||phase!=='saved')return
  let pending=false
  for(const r of preview.results){
   const current=cases.find(c=>c.id===r.id)
   if(!current?.signal){closePanel();return}
   const s=current.signal,box=body.querySelector('[data-status="'+r.id+'"]')
   const state=current.rev!==preview.revisions[r.id]?'stale':s.autoReview?.status
   const msg=status(r,state||(r.status==='eligible'?'unavailable':null),s.autoReview?.reason)
   box.dataset.outcome=state||r.status
   if(box.textContent!==msg)box.textContent=msg
   if(state==='pending')pending=true
  }
  if(!pending)clearInterval(timer)
 }
 function compare(saved){
  phase=saved?'saved':'preview'; error.textContent=''
  const {results}=preview
  const n=results.filter(x=>x.status==='eligible').length
  const title=saved?t('Đã lưu','Saved'):t('Xem trước','Preview')
  const top=saved?t('Mở hồ sơ để hỏi AI. Có thể hoàn tác trong 15 phút nếu các hồ sơ chưa thay đổi.','Open a case to ask AI. Undo is available for 15 minutes if the cases remain unchanged.'):
   t('Chưa lưu và chưa gọi AI.','Nothing saved. No AI calls yet.')
  const describe=x=>x.first?t('Âm từ T'+x.first+' · '+x.negative+' tuần âm · đáy T'+x.low,
    'First negative W'+x.first+' · '+x.negative+' negative weeks · low W'+x.low):t('Không có tuần âm','No negative weeks')
  const detail=row=>{
   const format=x=>type(x.kind)+' · '+t('T','W')+x.week+' · '+money(x.amount*1000000)
   const old=row.original
   return old?t('Sửa','Edit')+' #'+(row.index+1)+' · '+format(old)+' → '+format(row):t('Thêm','Add')+' · '+format(row)
  }
  body.innerHTML=`<h3 tabindex="-1">${title} · ${results.length} SME</h3><p>${top}</p>
   ${results.map(r=>`<section class="batchCase"><div><strong>${esc(r.id)} · ${esc(ledger.get(r.id)?.name||'')}</strong>
    ${saved?button('open:'+r.id,t('Xem hồ sơ','View case')):''}</div>
    <small>${preview.rows.filter(row=>row.id===r.id).map(detail).map(esc).join('<br>')}</small>
    <div class="batchMetrics">${[r.before,r.after].map((x,k)=>`<div><small>${k?t('Sau · gồm đệm','After · incl. buffer'):t('Trước · gồm đệm','Before · incl. buffer')}</small>
     <b>${money(x.need)}</b><small>${describe(x)}</small></div>`).join('')}</div>
    <p role="status" data-status="${r.id}" data-outcome="${r.status}">${esc(status(r))}</p></section>`).join('')}
   ${saved?'':`<p class="batchWarn">${t('Dự kiến','Estimated')} <strong>${n} SME · ${n*2} ${t('lượt API','API calls')}</strong> — ${n?t('có thể phát sinh phí. ','charges may apply. '):t('chỉ sàng lọc. ','screening only. ')}${t('Lưu sẽ làm hết hiệu lực phân tích, bản nháp và tư vấn trước đó trong sổ thử.','Saving invalidates previous analysis, drafts and advice in this test ledger.')}</p>`}`
  actions.innerHTML=saved?button('undo',t('Hoàn tác đợt này','Undo this batch'))+button('done',t('Về Radar','Back to Radar'),true):
    button('back',t('Sửa lại','Edit'))+button('apply',t('Lưu và theo dõi','Save and monitor'),true)
  modal.scrollTop=0;focus('h3')
  if(saved){
   clearInterval(timer);timer=setInterval(updateStatuses,1500);updateStatuses()
  }
 }
 modal.addEventListener('close',()=>clearInterval(timer),{once:true})
 body.addEventListener('input',event=>{
  const el=event.target,parent=rowOf(el)
  if(!parent||busy)return
  el.removeAttribute('aria-invalid');error.textContent=''
  const r=rows[Number(parent.dataset.row)]
  if(el.name==='id'){
   r.id=el.value.trim().toUpperCase()
   if(r.index!==''){r.amount='';r.week='';parent.querySelector('[name=amount]').value='';parent.querySelector('[name=week]').value=''}
   r.index=''
   parent.querySelector('small').textContent=ledger.get(r.id)?.name||''
   parent.querySelector('[name=index]').innerHTML=entries(r)
  }else if(el.name==='index'){
   r.index=el.value
   const entry=r.index===''?empty():ledger.get(r.id)?.entries[Number(r.index)]
   for(const name of ['kind','week','amount']){
    r[name]=entry[name];parent.querySelector('[name='+name+']').value=r[name]
   }
  }else if(['amount','kind','week'].includes(el.name))r[el.name]=el.value
 })
 modal.addEventListener('click',async event=>{
  const btn=event.target.closest('[data-batch]')
  if(!btn||busy||!active())return
  const [op,id]=btn.dataset.batch.split(':')
  if(op==='done')return closePanel()
  if(op==='open'){closePanel();try{await openCase(id,'chat')}catch(e){toast(requestError(e))}return}
  if(op==='remove'){
   const n=Number(rowOf(btn).dataset.row)
   rows.splice(n,1);if(!rows.length)rows.push(empty())
   return edit(Math.min(n,rows.length-1))
  }
  if(op==='add'){rows.push(empty());return edit(rows.length-1)}
  if(op==='sample'){
   if(rows.length===1&&!rows[0].id&&!rows[0].week&&!rows[0].amount)rows=[]
   if(rows.length+sample.length>30)return fail(t('Tối đa 30 dòng.','Up to 30 rows.'))
   const start=rows.length
   for(const [id,week,amount] of sample)rows.push({...empty(),id,week,amount,example:true})
   return edit(start)
  }
  if(op==='back'){edit(0);return}
  if(op==='previous'){
   if(S.lastBatch?.results.some(r=>!ledger.has(r.id)))return fail(t('Hồ sơ đã thay đổi.','A case has changed.'))
   preview=S.lastBatch;compare(true);return
  }
  if(op==='undo'){
   clearInterval(timer)
   actions.innerHTML=button('cancelUndo',t('Hủy','Cancel'))+button('restore',t('Xác nhận hoàn tác','Confirm undo'),true)
   error.textContent=t('Chỉ khôi phục các khoản điều chỉnh. Không khôi phục tư vấn cũ hay hoàn lượt AI.','Restores entries only. Old advice and spent AI calls cannot be restored.')
   focus('[data-batch=cancelUndo]');return
  }
  if(op==='cancelUndo'){compare(true);return}
  let data
  if(op==='preview'){data=read();if(!data)return}
  busy=true;modal.setAttribute('aria-busy','true')
  const controls=Array.from(modal.querySelectorAll('input,select,button'))
  controls.forEach(b=>b.disabled=true)
  try{
   if(op==='preview'){
    const info=await api('radar/batch/preview',{rows:data})
    if(active()){
     const snapshot=data.map(x=>({...x,original:x.index===null?null:ledger.get(x.id).entries[x.index]}))
     preview={...info,rows:snapshot,group};compare(false)
    }
   }else if(op==='apply'||op==='restore'){
    loading=true
    const undo=op==='restore'
    const res=await api('radar/batch/'+(undo?'undo':'apply'),{ticket:undo?preview.undo:preview.ticket})
    if(S!==session)return
    S.lastBatch=undo?null:{...preview,...res,expires:Date.now()+900000}
    await refresh()
    if(undo){
     if(active())closePanel()
     if(S===session)toast(t('Đã hoàn tác đợt thử.','Test batch restored.'))
    }else if(active()){
     preview=S.lastBatch;compare(true)
    }
   }
  }catch(e){
   if(active())fail(requestError(e))
   else if(S===session)toast(requestError(e))
  }finally{
   if(op==='apply'||op==='restore')loading=false
   busy=false;modal.removeAttribute('aria-busy')
   controls.forEach(b=>b.disabled=false)
  }
 })
 modal.addEventListener('cancel',event=>{if(busy)event.preventDefault()})
 edit()
}
