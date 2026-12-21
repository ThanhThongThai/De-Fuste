const test = require('node:test')
const assert = require('node:assert/strict')
const { readFileSync } = require('node:fs')
const { join } = require('node:path')
const vm = require('node:vm')

function workspace(role) {
  const ctx = {S:{role, turns:[]}, icons:{}, deskView:()=>'<rm/>', exchangeLink:()=>'',
    archivedChat:()=>'', askTable:()=>'', cashLabel:String}
  for (const name of ['components','screens','views']) {
    vm.runInNewContext(readFileSync(join(__dirname,'../static/'+name+'.js'),'utf8'),ctx)
  }
  return ctx
}

test('RM chat goes straight to the RM desk', ()=>{
  assert.equal(workspace('rm').chat({}),'<rm/>')
})

test('SME chat keeps the document, cash, privacy and sent-advice links', ()=>{
  const ui=workspace('sme')
  const c={id:'SME0001',name:'Mẫu',cash:Array(26).fill(1),buffer:0,need:0}
  assert.match(ui.chat({...c,pendingAnalysis:true}),/data-a="docs"/)
  assert.doesNotMatch(ui.chat(c),/data-a="myadvice"/)
  const html=ui.chat({...c,sent:{}})
  for(const key of ['detail','docs','myadvice','privacy','barWeek:26'])assert.ok(html.includes('data-a="'+key+'"'))
  assert.doesNotMatch(html,/data-a="(?:plans|picker|lab|evidence)"/)
})
