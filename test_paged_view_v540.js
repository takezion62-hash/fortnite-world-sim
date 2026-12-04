const fs=require('fs'),vm=require('vm'),assert=require('assert');
const worker=fs.readFileSync('worker.js','utf8'),html=fs.readFileSync('index.html','utf8');
const script=html.match(/<script>([\s\S]*?)<\/script>/)[1];new vm.Script(script);
const trace=[],messages=[];
const ctx={self:{postMessage:m=>messages.push(m)},console,JSON,Math,Number,Promise,Error,trace,fakePy:{globals:{set(){},delete(){}},runPython(code){
 if(code.includes('advance_days_browser')){trace.push('advance');return}
 if(code.includes("page_view('base')")){trace.push('base');return '{"paged":true,"rosterCount":15400}'}
 if(code.includes('page_dispatch')){trace.push('page');return '{"paged":true,"roster":[]}'}
 throw Error(code)
}}};
vm.createContext(ctx);vm.runInContext(worker,ctx);vm.runInContext("py=fakePy;initPromise=Promise.resolve();initialized=true;autosave=async()=>{trace.push('save')}",ctx);
(async()=>{
 await vm.runInContext("handle({id:1,op:'advance_days',arg:1,pagedView:true})",ctx);
 await vm.runInContext("handle({id:2,op:'page',arg:{section:'ranking'},pagedView:true})",ctx);
 assert.deepEqual(trace,['advance','save','base','page']);
 assert(messages.at(-2).result.paged&&messages.at(-1).result.paged);
 // Test real page loading functions with two requests resolved out of order.
 const start=script.indexOf('let pageToken=0'),end=script.indexOf("let teamRegion=",start);
 const nodes={content:{innerHTML:''},rankbody:{innerHTML:''}};const waiting=[];
 const u={data:{paged:true,rosterCount:15400,week:4,current_date:'2026-04-25',roster:[1]},tab:'概要',nameSource:null,nameIndex:new Map(),$:(id)=>nodes[id],call:(op,arg)=>new Promise(res=>waiting.push({arg,res})),renderNow:()=>{},status:()=>{},clearTimeout,rankBody:()=>'',region:'ALL',query:'',sort:'total',page:0};
 vm.createContext(u);vm.runInContext(script.slice(start,end),u);
 const first=u.requestPage();assert(!('roster' in u.data));
 u.tab='賞金ランキング';const second=u.requestPage();waiting[1].res({paged:true,roster:['new']});await second;
 waiting[0].res({paged:true,roster:['old']});await first;assert.equal(u.data.roster[0],'new');
 assert(html.includes('pagedView:true')&&html.includes('clearTimeout(searchTimer)'));
 console.log('PAGED WORKER SAVE ORDER AND STALE RESPONSE GUARD PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
