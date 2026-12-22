// Text only, held for the current signed-in tab. Never execute or replay stored markup.
const chatPrefix='df71-conversation:'
function chatId(c=S.c){
 const scope=[S.chatScope,S.role,c.id,c.grantedAt]
 if(c.profileCheck?.locked)scope.push('evidence',c.rev)
 return chatPrefix+JSON.stringify(scope)
}
function forgetTranscripts(){
 try{for(const key of Object.keys(sessionStorage))if(key.startsWith(chatPrefix))sessionStorage.removeItem(key)}catch{}
 S.archived=[];S.transcriptId=null;S.ivOwn=null;S.failedChat=null
}
function loadTranscript(){
 const c=S.c
 if(!c?.consent){
   if(c)try{for(const key of Object.keys(sessionStorage)){
     if(key.startsWith(chatPrefix)&&JSON.parse(key.slice(chatPrefix.length))[2]===c.id)sessionStorage.removeItem(key)
   }}catch{}
   S.ivOwn=null;S.archived=[];S.transcriptId=null;S.failedChat=null;return
 }
 const id=chatId(),started=c.intake?.started
 if(S.transcriptId!==id&&c.profileCheck?.locked)S.turns=[]
 if(S.transcriptId===id&&S.turns.length)return
 let saved={}
 try{saved=JSON.parse(sessionStorage.getItem(id)||'{}')||{}}catch{}
 if(!S.turns.length)S.archived=Array.isArray(saved.list)?saved.list.filter(v=>v&&typeof v.q==='string'&&typeof v.a==='string'):[]
 if(S.transcriptId!==id)S.ivOwn=null
 S.transcriptId=id
 if(!isCustomer()||!started||c.intake.status==='stopped'||!c.intake.events.length){
   S.ivOwn=null
 }else if(S.ivOwn?.session!==started&&saved.session===started&&Array.isArray(saved.words)){
   const turns={}
   for(const [n,time,text] of saved.words){
     if(c.intake.events[n]?.when===time&&typeof text==='string')turns[n]=text
   }
   S.ivOwn={session:started,turns}
 }
}
function storeTranscript(){
 const c=S.c
 if(!c?.consent||!S.chatScope)return
 const session=isCustomer()?c.intake?.started:null
 const words=session&&S.ivOwn?.session===session?Object.entries(S.ivOwn.turns).map(([n,t])=>[n,c.intake.events[n]?.when,t]):[]
 const list=[...(S.archived||[]),...S.turns.filter(x=>!x.blocked).map(x=>({
   q:String(x.query||''),a:(x.writer==='CALCULATION'
      ?[x.extra.notice,x.lead,x.title,x.body,x.decision]
      :[x.lead||x.title||x.text,...(x.reasoning||[]).map(r=>r.text),x.body,x.ask]).filter(Boolean).join('\n\n')
 }))]
 try{sessionStorage.setItem(chatId(),JSON.stringify({session,words,list}))}
 catch{if(!S.storageWarned){S.storageWarned=true;toast('Không lưu được bản xem lại trong thẻ này. Tránh tải lại trang.')}}
}
function clearConversation(){
 S.archived=[];S.turns=[];S.failedChat=null
 storeTranscript()
}
function archivedChat(){
 if(!S.archived?.length)return ''
 return `<section class="chatPast"><div>Các tin trước · Số liệu có thể đã thay đổi</div>${S.archived.map(v=>`<div class="chatOldQ">${esc(v.q)}</div><div class="chatOldA">${esc(v.a)}</div>`).join('')}</section>`
}
function chatRemoveError(){
 document.querySelector('#chatFailure')?.remove()
 S.failedChat=null
}
function chatFailed(kind,q,err){
 const root=kind==='iv'?$('#ivThread'):kind==='rm'?$('.dkInner'):$('.messages')
 if(!root||!S.c?.consent)return
 chatRemoveError()
 const msg=requestError(err),blocked=/nhận dạng|định danh|mật khẩu|bí mật|hồ sơ khác|personal (?:data|information)|password|identity|secret|another (?:case|customer|profile)/i.test(msg)
 const field=kind==='iv'?$('#ivInput'):$('#question')
 S.failedChat={kind,q,id:S.c.id}
 // A rejected assumption needs a correction, not another paid attempt.
 const clarify=kind==='rm'&&err.status===422
 const title=clarify?'Cần làm rõ':err.name==='AbortError'?'Đã dừng chờ':'Chưa nhận được phản hồi'
 const retry=blocked||clarify?'':btn('msgRetry','Gửi lại','RefreshCcw','btn')
 root.insertAdjacentHTML('beforeend',`<div id="chatFailure" class="chatFail"><div class="${blocked?'chatRedacted':'chatOldQ'}">${blocked?'Nội dung cần sửa · Chỉ bạn xem được':esc(q)}</div><div class="chatProblem" role="alert"><b>${title}</b><p>${esc(msg)}</p><div class="chatRetry">${retry}${btn('msgEdit','Sửa tin nhắn','Pencil','lnk')}${btn('msgDismiss','Bỏ qua','','lnk')}</div></div></div>`)
 if(field&&!field.value)field.value=q
 const box=kind==='rm'?$('.deskFeed'):root
 box.scrollTop=box.scrollHeight
}
function messageAction(a){
 const failed=S.failedChat
 if(!failed||failed.id!==S.c.id||!S.c.consent)return
 const field=failed.kind==='iv'?$('#ivInput'):$('#question')
 if(!field)return
 if(a==='msgDismiss'){
    if(field.value===failed.q){field.value='';S.rmDrafts?.delete(failed.id)}
    return chatRemoveError()
 }
 if(!field.value)field.value=failed.q
 field.focus({preventScroll:true})
 if(a==='msgEdit'){field.setSelectionRange(field.value.length,field.value.length);return}
 if(a==='msgRetry')return failed.kind==='iv'?field.form.requestSubmit():ask(field.value)
}
function optimisticAnswer(q){
 const root=$('#ivThread')
 if(!root)return
 chatRemoveError()
 root.querySelector('.ivFree')?.remove()
 root.insertAdjacentHTML('beforeend',`<div class="ivAnswer" id="ivQueued"><span>Bạn · Đang gửi</span><span class="original" translate="no">${esc(q)}</span></div><div class="chatThinking" id="ivThinking" role="status">${ivMark()}${inlinePending('Đang trả lời…')}</div>`)
 root.scrollTop=root.scrollHeight
}
