const fs = require('node:fs')
const path = require('node:path')
const vm = require('node:vm')
const test = require('node:test')
const assert = require('node:assert/strict')

const bundle = ['en.js','language.js'].map(file =>
  fs.readFileSync(path.resolve(__dirname, '../static', file), 'utf8')).join('\n')

function setup(saved) {
  let click, mutated
  const attrs = {}
  const node = (data,protectedText=false) => ({
    nodeType:3, data, parentElement:{closest:()=>protectedText}, isConnected:true
  })
  const el = (...childNodes) => ({
    childNodes, nodeType:1, matches:()=>false, hasAttribute:()=>false
  })
  const label = node('Đăng nhập')
  const message = node('Tuần 4 · 200.000.000 đ',true)
  const caption = node('De Fuste · Tư vấn vốn lưu động')
  const field = { ...el(),matches:s=>s.includes('input'),value:'Giữ nguyên 02/01/2027',
    hasAttribute:k=>k==='placeholder',getAttribute:k=>attrs[k],setAttribute:(k,v)=>attrs[k]=v }
  attrs.placeholder='Nhắn theo cách của bạn…'
  const doc = {
    documentElement:{},body:el(label,message,field),
    addEventListener:(_,fn)=>click=fn,querySelectorAll:()=>[],
    querySelector:sel=>sel==='title'?el(caption):null
  }
  const context = {
    document:doc,localStorage:{getItem:()=>saved,setItem:(k,v)=>saved=v},
    MutationObserver:class {constructor(f){mutated=f} observe(){}}
  }
  const lang=vm.runInNewContext(bundle+'\nlanguage',context)
  const select=locale=>click({target:{closest:()=>({dataset:{language:locale}})}})
  const insert=n=>mutated([{type:'childList',addedNodes:[n]}])
  return {lang,doc,field,attrs,caption,label,message,select,node,insert,stored:()=>saved}
}

test('VI and EN preserve the focused field, original chat and amounts on a round trip',()=>{
  const {lang,doc,attrs,label,message,caption,field,select,stored}=setup()
  assert.equal(lang.code,'vi')
  select('en')
  assert.equal(stored(),'en')
  assert.equal(doc.documentElement.lang,'en')
  assert.equal(caption.data,'De Fuste · Working capital advisory')
  assert.equal(label.data,'Sign in')
  assert.equal(attrs.placeholder,'Write in your own words…')
  assert.equal(field.value,'Giữ nguyên 02/01/2027')
  assert.equal(message.data,'Tuần 4 · 200.000.000 đ')
  select('vi')
  assert.equal(caption.data,'De Fuste · Tư vấn vốn lưu động')
  assert.equal(attrs.placeholder,'Nhắn theo cách của bạn…')
  assert.equal(label.data,'Đăng nhập')
  assert.equal(stored(),'vi')
})

test('restored preference reaches titles and async updates without replacing a newer label',()=>{
  const {lang,caption,node,insert,select,doc}=setup('en')
  assert.equal(caption.data,'De Fuste · Working capital advisory')
  assert.match(lang.picker(),/data-language="en"[^>]+aria-pressed="true"/)
  const n=node('Tuần 4 · 200.000.000 đ')
  doc.body.childNodes.push(n)
  insert(n)
  insert(n)
  assert.equal(n.data,'Week 4 · 200,000,000 VND')
  n.data='Tuần 6'
  insert(n)
  select('vi')
  assert.equal(n.data,'Tuần 6')
  assert.equal(setup('fr').lang.code,'vi')
})

test('amounts, duration, rate, date and validation stay distinct in English',()=>{
  const {lang}=setup('en')
  const cases=[
    ['0 đ','VND 0'],['200.000.000 đ','200,000,000 VND'],['1,7%','1.7%'],
    ['1 tuần','1 week'],['2 tuần','2 weeks'],['1.001 tuần','1,001 weeks'],
    ['Hạn thanh toán 02/01/2027','Payment deadline 02/01/2027'],
    ['Số kỳ chia đều gốc phải là số nguyên từ 1 đến 6.','Enter a whole number from 1 to 6 for equal principal installments.'],
    ['Tôi có 3.000.000 đồng chưa chắc chắn đâu','Tôi có 3.000.000 đồng chưa chắc chắn đâu']
  ]
  for (let [vi,en] of cases) assert.equal(lang.text(vi),en)
})

test('English intake fields can switch back without mutating the server response',()=>{
  const {lang,select}=setup('en')
  const data={facts:{
    cash:{label:'Usable funds',display:'70,000,000 VND'},
    dueRelative:{label:'Payment deadline',display:'in 2 weeks'}
  },prompt:'Keep 2 weeks as a relative deadline.'}
  const view=lang.intakeView(data)
  assert.equal(view.prompt,data.prompt)
  assert.equal(lang.text(view.facts.cash.display),'70,000,000 VND')
  assert.equal(lang.text(view.facts.dueRelative.display),'in 2 weeks')
  assert.equal(lang.text('trong 2 tuần'),'within 2 weeks')
  assert.equal(lang.text('sau 1 tuần'),'after 1 week')
  assert.equal(lang.text('trong tuần'),'this week')
  assert.equal(lang.text('ngày mai'),'tomorrow')
  select('vi')
  assert.equal(lang.text(view.facts.dueRelative.display),'2 tuần nữa')
  assert.equal(lang.text(view.facts.cash.display),'70.000.000 đ')
  assert.equal(data.facts.cash.display,'70,000,000 VND')
  assert.equal(data.facts.dueRelative.display,'in 2 weeks')
})
