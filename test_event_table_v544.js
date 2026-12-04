const fs=require('fs'),vm=require('vm'),assert=require('assert');
const html=fs.readFileSync('index.html','utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
new vm.Script(script);
const start=script.indexOf('let currentEvent,eventTableToken=0;'),end=script.indexOf('async function act(',start);
const nodes={modal:{open:false,showModal(){this.open=true}},detail:{innerHTML:''},round:{value:'決勝'},roundQuery:{value:''},roundtable:{innerHTML:''},roundpages:{innerHTML:''}};
const calls=[],esc=x=>String(x??''),ctx={profileToken:0,profileEpoch:0,stopReplay(){},$:id=>nodes[id],esc,fmt:String,kinds:{},playerLinks:(ids,lookup,homes,region)=>ids.map(id=>homes[id]+'@'+region+':'+lookup(id)).join('/'),tacticSequence:()=>'',call:(op,arg)=>new Promise(res=>calls.push({op,arg,res}))};
vm.createContext(ctx);vm.runInContext(script.slice(start,end),ctx);
const response=(id,round,page=0)=>({id,round,round_labels:['決勝','予選'],kind:'cash',region:'ASIA',format:'solo',pool:100,rows:[{rank:page*50+1,players:[id],points:3,kills:1,vr:0}],names:{[id]:'name-'+id},homes:{[id]:'EU'},count:105,total:105,page});
(async()=>{
 const a=ctx.openEvent('old'),b=ctx.openEvent('new');assert(nodes.modal.open);
 assert.equal(calls.length,2);assert.equal(calls[1].op,'event_table');
 calls[1].res(response('new','決勝'));assert.equal(await b,true);
 calls[0].res(response('old','決勝'));assert.equal(await a,false);
 assert(nodes.roundtable.innerHTML.includes('EU@ASIA:name-new')&&!nodes.roundtable.innerHTML.includes('name-old'));
 assert(nodes.roundpages.innerHTML.includes('1–50 / 105'));
 nodes.round.value='予選';const c=ctx.roundTable(0),d=ctx.roundTable(1);
 assert.equal(calls[3].arg.page,1);calls[3].res(response('new','予選',1));await d;
 calls[2].res(response('old','予選'));await c;
 assert(nodes.roundtable.innerHTML.includes('name-new')&&!nodes.roundtable.innerHTML.includes('name-old'));
 assert(nodes.roundpages.innerHTML.includes('51–100 / 105'));
 const e=ctx.roundTable(2);ctx.profileEpoch++;calls[4].res(response('old','予選',2));await e;
 assert(!nodes.roundtable.innerHTML.includes('name-old'));
 console.log('EVENT TABLE PAGING AND STALE RESPONSE PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
