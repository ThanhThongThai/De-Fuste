const test=require('node:test')
const assert=require('node:assert/strict')
const vm=require('node:vm')
const fs=require('node:fs'),path=require('node:path')
function setup(locale='en'){
 const context={localStorage:{getItem:()=>locale},sessionStorage:{getItem:()=>null},
   MutationObserver:class{observe(){}},document:{documentElement:{},addEventListener(){},querySelector(sel){return sel==='title'?{}:null}}}
 const read=file=>fs.readFileSync(path.join(__dirname,'../static',file+'.js'),'utf8')
 const files=['en','language','icons','components','screens','views','insights','interview','chat-state','desk','signals','profile']
 return vm.runInNewContext([...files.map(read),read('app').split('setInterval(checkState,')[0],
   "S.role='rm';S.login='rm';S.page='list';S.c={id:'SME0009'};({S,picks,groupSwitch,home,tableContents,deskView,shell,profilePage,profileLab,profileTurn,chatId,caseTabs})"].join('\n'),context)
}
function held(){
 return {id:'SME1339',consent:true,rev:1,intake:{locked:true,status:'idle'},name:'Test',
   docs:[{name:'Bank statement',code:'sao_ke',state:'thieu'}],
   profileCheck:{portal:true,locked:true,available:0,total:1,phase:'idle',missing:['sao_ke'],pending:[],absent:[],declared:[],checks:['documents','cash_evidence','review']}}
}
test('new customer directory is separate, searchable in both languages and permission scoped',()=>{
 const u=setup()
 assert.doesNotMatch(u.groupSwitch(true)+u.picks(''),/group:new|SME0000/)
 u.S.newCustomer={id:'SME0000',phase:'idle'}
 assert.match(u.groupSwitch(true),/group:new/)
 assert.doesNotMatch(u.groupSwitch(false),/group:new/)
 for(const key of ['new customer','khách mới','SME0000']){
   u.S.q=key
   assert.match(u.picks(key),/switch:SME0000/)
   assert.match(u.tableContents(),/open:SME0000/)
 }
 u.S.newList=true
 assert.match(u.home(),/group:new" aria-pressed="true/)
 assert.doesNotMatch(u.home(),/data-a="export"|signalReview|26 tuần/)
})
test('before review the ordinary chat and analysis links open evidence only',()=>{
 for(const locale of ['en','vi']){
   const u=setup(locale),c=held()
   u.S.page='chat';u.S.c=c
   const chat=u.shell(c,u.deskView(c))
   assert.doesNotMatch(chat.split('</aside>')[0],/data-a="(profile|intake)"/)
   assert.match(u.caseTabs(c),/data-a="intake"/)
   for(const key of ['chat','profile','lab','sendChat'])assert.ok(chat.includes('data-a="'+key+'"'))
   assert.match(chat,/Bank statement/)
   assert.doesNotMatch(chat+u.profileLab(c),/data-a="(cpOpen|draft|labAuto|labStart|workTools)"/)
   assert.match(u.profilePage(c),/request:sao_ke/)
   u.S.turns.push(u.profileTurn(c,'<unsafe>',['documents','cash_evidence']))
   assert.match(u.deskView(c),/&lt;unsafe&gt;/)
   assert.doesNotMatch(u.deskView(c),/data-a="draft/)
   assert.notEqual(u.chatId(c),u.chatId({...c,rev:2}))
   assert.notEqual(u.chatId(c),u.chatId({...c,profileCheck:{locked:false}}))
 }
})
test('non-portal records with missing documents retain baseline analysis and no pretend send',()=>{
 const u=setup(),c=held()
 c.profileCheck.locked=c.profileCheck.portal=false
 c.intake=null
 assert.match(u.deskView(c),/cpOpen/)
 assert.match(u.profilePage(c),/data-a="lab"/)
 assert.doesNotMatch(u.profilePage(c),/request:sao_ke/)
 assert.match(u.profilePage(c),/pfCopy/)
})
