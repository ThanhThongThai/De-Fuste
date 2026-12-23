// Localize only UI copy. Keep the server's case, evidence, submitted text and form values intact.
const language = (() => {
  const key = 'de-fuste.language'
  let current = 'vi'
  try { if (localStorage.getItem(key) === 'en') current = 'en' } catch {}
  const attrs = ['aria-label', 'aria-description', 'aria-valuetext', 'title', 'placeholder', 'alt', 'data-label', 'data-calc-label']
  const protectedContent = [
    '[translate="no"]','script','style','code','pre','textarea','[contenteditable=true]',
    '.queryBubble','.dkBubble','.chatOldQ','.chatOldA','.reviewCopy','.keyAnswer','.detailFacts',
    '.moreFacts p','.dfArgument','.observation p','.dkLead','.dkPara','.df-live','.ivLogEvent > p:first-of-type',
    '.co b','.dkWho b','.selnm b:not([data-ui-label])','.titleCo h1','.chatSub','.chatProfile > .row b'
  ].join(',')
  // Longest match first for composed labels such as "Tuần 4 · 30.000.000 đ".
  const quote = s=>s.replace(/[.*+?^$(){}|[\]\\]/g,'\\$&')
  const fragments = Object.keys(englishUI).filter(s=>!/^\d/.test(s)).sort((a,b)=>b.length-a.length)
  const afterWord = fragments.filter(s=>/^[.,%/]/.test(s)).map(quote)
  const words = fragments.filter(s=>!/^[.,%/]/.test(s)).map(quote)
  const labels = new RegExp('(?:'+afterWord.join('|')+'|(?<![\\p{L}\\p{M}\\p{N}_])(?:'+words.join('|')+'))(?![\\p{L}\\p{M}\\p{N}_])','gu')
  const number = /(?<![\d./])\d{1,3}(?:\.\d{3})+(?:,\d+)?(?![\d/])|(?<![\d,])\b\d+,\d{1,3}(?=\s*(?:%|$))/gu
  const formatNumbers = part=>part.replace(number,n=>n.replace(/[.,]/g,x=>x===','?'.':','))
  function toEnglish(value) {
    const copy = value.trim()
    if (!copy) return value
    // Only linked cases have a registered name. The unlinked form uses a UI label.
    if (typeof S !== 'undefined' && S?.c?.name && !S.c.unlinked && copy.includes(S.c.name)) {
      const name=S.c.name
      return value.split(name).map(toEnglish).join(name)
    }
    const clean = copy.replace(/\s+/g,' ')
    const gap=/^Thiếu ([\d.]+) đ cho đợt chi\.(?: Mức muốn vay (cao|thấp) hơn ([\d.]+) đ\.)?$/.exec(clean)
    if(gap) {
      const difference=gap[2]?' The requested amount is '+formatNumbers(gap[3])+' VND '+(gap[2]==='cao'?'higher':'lower')+'.':''
      return value.replace(copy,'Provisional payment gap of '+formatNumbers(gap[1])+' VND.'+difference)
    }
    // The checklist can contain any subset of fields, in priority order.
    const list=/^(Cần làm rõ thêm về|Có thể bổ sung sau về) (.+)\.$/.exec(clean)
    if (list) {
      const items=list[2].split(', ').map(s=>englishUI[s.charAt(0).toUpperCase()+s.slice(1)])
      if (items.every(Boolean)) {
        const prefix=list[1]==='Cần làm rõ thêm về'?'Clarify':'You can provide these details later'
        return value.replace(copy,()=>prefix+' · '+items.join(' · '))
      }
    }
    const dateQuestion=/^Với mốc ([^,]+), anh\/chị (phải thanh toán|dự kiến nhận tiền) vào ngày nào trên lịch\?$/.exec(clean)
    if (dateQuestion) {
      const when=toEnglish(dateQuestion[1])
      if (when!==dateQuestion[1]) {
        const question=dateQuestion[2]==='phải thanh toán'?'What is the exact payment date?':'On what date do you expect to receive the money?'
        return value.replace(copy,()=>`You mentioned “${when}”. ${question}`)
      }
    }
    const relative=/^(?:(trong|sau) )?(\d{1,3}) (ngày|tuần|tháng)( nữa| tới| sau| kế tiếp)?$/.exec(clean)
    if (relative && (relative[1] || relative[4])) {
      const unit={'ngày':'day','tuần':'week','tháng':'month'}[relative[3]]
      const prep=relative[1]==='trong'?'within':relative[1]==='sau'?'after':'in'
      return value.replace(copy,prep+' '+relative[2]+' '+unit+(relative[2]==='1'?'':'s'))
    }
    if (/^Trong \d+ tổ hợp, \d+ giữ đủ đệm suốt$/.test(clean)) {
      const [total,count]=clean.match(/\d+/g)
      return value.replace(copy, count+' of '+total+' combinations maintain the buffer throughout')
    }
    if (/^tuần \d+$/.test(clean)) return value.replace('tuần ', 'week ')
    if (/^T(?:[1-9]|1\d|2[0-6])$/.test(clean)) return value.replace('T', 'W')
    let result = Object.hasOwn(englishUI,clean) ? englishUI[clean] : null
    if (result === null) {
      // Translate only known phrases. Never substitute a label into part of an amount.
      let offset = 0
      result = ''
      for(const m of copy.matchAll(labels)){
        result += formatNumbers(copy.slice(offset,m.index)) + englishUI[m[0]]
        offset = m.index + m[0].length
      }
      result = (result + formatNumbers(copy.slice(offset)))
        .replace(/(?<![\d,.])\b1 businesses need /g,'1 business needs ')
        .replace(/\s+\?/g,'?')
        .replace(/\bVND days (?=\d{2}\/\d{2}\/\d{4}\b)/g,'VND due on ')
        .replace(/\bVND\/tháng(?=[.\s]|$)/gu,'VND/month')
        .replace(/\b1 orders ×/g,'1 order ×')
        .replace(/\/(months|years|days)\b/g,(_,unit)=>'/'+unit.slice(0,-1))
        .replace(/(?<![\d,.])\b1 (weeks|months|days|turns|installments|cases|years|employees)\b/g,(_,u)=>'1 '+u.slice(0,-1))
        .replace(/(?<![\d,.])\b1 mixes\b/g,'1 mix')
        .replace(/(?<![\d,.])\b1 businesses\b/g,'1 business')
    }
    // Preserve unknown narrative as written instead of mixing languages or changing its figures.
    if (/[À-ÖØ-öø-ÿĂăĐđĨĩŨũƠơƯưẠ-ỹ]/u.test(result.replace(/HĐ_\d+/gu,''))) return value
    return value.replace(copy,()=>result)
  }
  const text = value => current === 'en' ? toEnglish(value) : value
  // Intake facts can arrive in English. Use reversible labels on a display-only copy.
  // Do not feed localized text back into the case, history, chat or review actions.
  const sourceLabels=new Map(Object.entries(englishUI).map(([vi,en])=>[en,vi]))
  const periodNames={day:'ngày',week:'tuần',month:'tháng'}
  function factDisplay(value) {
    if (typeof value!=='string') return value
    const duration=/^(?:(within|after|in) )?(\d+) (day|week|month)s?$/.exec(value)
    if (duration) {
      const pre=duration[1]==='within'?'trong ':duration[1]==='after'?'sau ':''
      return pre+duration[2]+' '+periodNames[duration[3]]+(duration[1]==='in'?' nữa':'')
    }
    if (/^-?\d{1,3}(?:,\d{3})* VND$/.test(value)) return value.replaceAll(',','.').replace(/ VND$/,' đ')
    return sourceLabels.get(value)||value
  }
  function intakeView(iv) {
    if (!iv?.facts) return iv
    const facts={}
    for(const [k,item] of Object.entries(iv.facts)) {
      facts[k]={...item,label:sourceLabels.get(item.label)||item.label,display:factDisplay(item.display)}
    }
    return {...iv,facts}
  }
  const sources = new WeakMap()
  // Preserve node identity, keyboard focus, drafts, open dialogs and scroll position on a switch.
  function update(node, field, value, write) {
    if (!value || !value.trim()) return
    let fields = sources.get(node)
    const old = fields?.[field]
    if (!old && current === 'vi') return
    const source = old?.view === value ? old.source : value
    // Dates and amounts in summaries are individually emphasized. In a
    // separate text node before a date, "ngày" introduces the date.
    const beforeDate = field==='text' && source.trim()==='ngày' &&
      /^\d{2}\/\d{2}\/\d{4}$/.test(node.nextSibling?.textContent?.trim()||'')
    const view = current==='en' && beforeDate ? source.replace('ngày','on') : text(source)
    if (value !== view) {
      if (!fields) sources.set(node,fields={})
      fields[field] = {source,view}
      write(view)
    } else if (old && old.view !== value) delete fields[field]
  }
  function translate(node) {
    if (node.nodeType === 3) {
      if (!node.parentElement || node.parentElement.closest(protectedContent)) return
      update(node,'text',node.data,v=>node.data=v)
      return
    }
    if (node.nodeType !== 1 || node.matches('script,style,[translate="no"]')) return
    for (const attr of attrs) {
      if (node.hasAttribute(attr)) update(node,attr,node.getAttribute(attr),v=>node.setAttribute(attr,v))
    }
    if (node.matches('textarea,input,[contenteditable=true]')) return
    for (const child of node.childNodes) translate(child)
  }
  function picker(){
    const choice=(id,name)=>'<button type="button" data-language="'+id+'" lang="'+id+'" aria-label="'+name+'" title="'+name+'" aria-pressed="'+(id===current)+'">'+id.toUpperCase()+'</button>'
    return '<div class="dfLocale" role="group" translate="no" aria-label="Ngôn ngữ / Language">'+choice('vi','Tiếng Việt')+choice('en','English')+'</div>'
  }
  function apply(next) {
    if (!['vi','en'].includes(next)) return
    current = next
    try { localStorage.setItem(key,current) } catch {}
    document.documentElement.lang=current
    document.querySelectorAll('[data-language]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.language===next)))
    translate(document.body)
    translate(document.querySelector('title'))
    if(typeof profileLocale==='function')profileLocale()
    const periods=document.querySelector('#cpPeriods[aria-invalid="true"]')
    if (periods) cpCheckPeriods(periods)
  }
  document.documentElement.lang=current
  translate(document.querySelector('title'))
  document.addEventListener('click',e=>{
    const button=e.target.closest('[data-language]')
    if(button && button.dataset.language!==current) apply(button.dataset.language)
  })
  // Include streamed chat, dynamically loaded tables, alerts and dialogs.
  const observer=new MutationObserver(records=>{
    for(const change of records) {
      if(change.type==='childList') {
        for(const node of change.addedNodes) if(node.isConnected) translate(node)
      } else if (change.target.isConnected) translate(change.target)
    }
  })
  observer.observe(document.body,{childList:true,characterData:true,subtree:true,attributes:true,attributeFilter:attrs})
  observer.observe(document.querySelector('title'),{childList:true,characterData:true,subtree:true})
  return {picker, text, intakeView, get code(){return current}}
})()
