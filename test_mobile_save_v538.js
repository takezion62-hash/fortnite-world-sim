const fs=require('fs'),vm=require('vm'),assert=require('assert');
const worker=fs.readFileSync('worker.js','utf8'),html=fs.readFileSync('index.html','utf8');
new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1]);
const trace=[],messages=[];
const ctx={self:{postMessage:m=>messages.push(m)},console,JSON,Math,Number,Promise,Error,trace,fakePy:{runPython(code){
 if(code==='service.SAVE_GZIP_LEVEL=1'){trace.push('low-memory');return}
 if(code.includes('advance_days_browser')){trace.push('advance');return}
 if(code.includes('summary(browser=True)')){trace.push('summary');return '{"roster":[]}'}
 throw Error(code)
}}};
vm.createContext(ctx);vm.runInContext(worker,ctx);
vm.runInContext("py=fakePy;initPromise=Promise.resolve();initialized=true;autosave=async()=>{trace.push('save');assertLowMemory()}",ctx);
ctx.assertLowMemory=()=>assert.equal(vm.runInContext('lowMemory',ctx),true);
(async()=>{
 await vm.runInContext("handle({id:1,op:'advance_days',arg:1,lowMemory:true})",ctx);
 await vm.runInContext("handle({id:2,op:'advance_days',arg:1,lowMemory:true})",ctx);
 assert.deepEqual(trace,['low-memory','advance','save','summary','advance','save','summary']);
 assert(messages.filter(m=>m.result).length===2);
 assert(html.includes("navigator.maxTouchPoints>1")&&html.includes('lowMemory:lowMemoryDevice'));
 assert(html.includes('前回中断した工程')&&html.includes('clearAdvanceStage()'));
 console.log('MOBILE LOW MEMORY PROFILE BEFORE SIMULATION AND INTERRUPTED STAGE PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
