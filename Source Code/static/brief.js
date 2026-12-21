// Explanations are RM-only. No remote generation on navigation, polling or printing.
function dfStory(brief,i,note){
 if(!brief)return ''
 const b=note?{...brief,...note}:brief
 const active=i&&!note&&i.canNarrate
 const writer=active?S.live&&canUseGPT(S.usage)?btn('ivNarrate','Viết nhận định AI','Sparkles','btn primary'):btn('config','Thông tin trợ lý','Sparkles','lnk'):''
 return `<div class="dfStory">
  <div class="dfByline">${ic(note?'Sparkles':'ScanSearch',17)}<b>${note?'Nhận định AI':'Tóm tắt dữ kiện'}</b><span>${note?'Bản nháp · RM kiểm tra':i?.report?.live?'Theo phiếu đã gửi':'Theo lời khách'}</span></div>
  ${writer?`<div class="dfWriter" aria-live="polite">${writer}<small>${S.live&&canUseGPT(S.usage)?'1 lượt có phí · Chỉ gửi thông tin đã lọc':'Chưa có nhận định của AI'}</small></div>`:''}
  ${i?.briefNotice?`<p class="dfBriefAlert" role="alert">${esc(i.briefNotice)}</p>`:''}
  <h2>${esc(b.heading)}</h2>
  <p>${emphasis(b.reading)}</p>
  ${brief.example?`<p class="dfIllustration">${emphasis(brief.example)}${note&&brief.stress?' '+emphasis(brief.stress):''}</p>`:''}
  <p>${emphasis(b.alternative)}</p>
  ${brief.update?`<p class="dfNewInfo">${emphasis(brief.update)}</p>`:''}
  <p class="dfFirst">${emphasis(b.action)}</p>
 </div>`
}
async function dfNarrate(c){
 if(isCustomer()||!c.intake?.canNarrate||loading)return
 if(!S.live||!canUseGPT(S.usage))return modePanel()
 loading=true
 const target=$('.dfWriter')
 const before=target?.innerHTML
 if(target)target.innerHTML=inlinePending('AI đang đối chiếu hai khả năng và viết nhận định')
 try{
  const response=await post('interview/brief',{live:true},AbortSignal.timeout(90000))
  if(c!==S.c||S.page!=='intake')return
  S.c=response
  await connection()
  render()
  if(response.intake?.commentary)toast('Đã lưu nhận định AI cho lượt này.')
 }catch(e){toast(requestError(e))}
 finally{
  loading=false
  if(target?.isConnected)target.innerHTML=before
 }
}
