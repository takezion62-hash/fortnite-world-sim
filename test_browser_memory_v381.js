const fs=require('fs'),assert=require('assert'),vm=require('vm');
const worker=fs.readFileSync('worker.js','utf8'),html=fs.readFileSync('index.html','utf8');
new vm.Script(worker);new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1]);
const trace=[],messages=[];let saveFails=false;
const ctx={self:{postMessage:m=>messages.push(m)},console,JSON,Math,Number,Promise,Error,trace,failSave:()=>saveFails,fakePy:{runPython(code){if(code.includes('advance_days_browser'))trace.push('advance');else if(code.includes('summary(browser=True)')){trace.push('summary');return '{"roster":[]}'}else if(code.includes('discard_browser_state'))trace.push('discard');else throw Error(code)}}};
vm.createContext(ctx);vm.runInContext(worker,ctx);
vm.runInContext("py=fakePy;initPromise=Promise.resolve();initialized=true;autosave=async()=>{trace.push('save');if(failSave())throw Error('quota')}",ctx);
(async()=>{
 await vm.runInContext("handle({id:1,op:'advance_days',arg:1})",ctx);
 assert.deepEqual(trace,['advance','save','summary']);assert(messages.at(-1).result);
 trace.length=0;saveFails=true;
 await vm.runInContext("handle({id:2,op:'advance_days',arg:1})",ctx);
 assert.deepEqual(trace,['advance','save','discard']);assert(messages.at(-1).error);
 assert.equal(vm.runInContext('initialized',ctx),false);
 await vm.runInContext("handle({id:3,op:'advance_days',arg:1})",ctx);
 assert.deepEqual(trace,['advance','save','discard']);
 assert(html.includes("if(!local&&op==='advance_days'){if(await render())status('保存済み · ブラウザ')}"));
 console.log('BROWSER SAVE BEFORE SUMMARY AND FAILURE LOCK PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
