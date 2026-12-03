const fs=require('fs'),assert=require('assert'),vm=require('vm');
const worker=fs.readFileSync('worker.js','utf8'),html=fs.readFileSync('index.html','utf8');
new vm.Script(worker);new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1]);
const trace=[],messages=[];let fail=false;
const ctx={self:{postMessage:m=>messages.push(m)},console,JSON,Math,Number,Promise,Error,trace,failSave:()=>fail,fakePy:{globals:{set(){}},runPython(code){if(code.includes('career_command'))trace.push('career');else if(code.includes('summary(browser=True)')){trace.push('summary');return '{"roster":[],"career_mode":{"id":"USER-001"}}'}else if(code.includes('discard_browser_state'))trace.push('discard');else throw Error(code)}}};
vm.createContext(ctx);vm.runInContext(worker,ctx);
vm.runInContext("py=fakePy;initPromise=Promise.resolve();initialized=true;autosave=async()=>{trace.push('save');if(failSave())throw Error('quota')}",ctx);
(async()=>{
 await vm.runInContext("handle({id:1,op:'career_create',arg:{}})",ctx);
 assert.deepEqual(trace,['career','save','summary']);assert(messages.at(-1).result.career_mode);
 trace.length=0;fail=true;await vm.runInContext("handle({id:2,op:'career_plan',arg:{}})",ctx);
 assert.deepEqual(trace,['career','save','discard']);assert(messages.at(-1).error);assert.equal(vm.runInContext('initialized',ctx),false);
 assert(html.includes("tab==='選手育成'"));assert(html.includes("saveCareerPlan(true)"));
 console.log('CAREER WORKER SAVE BEFORE RENDER AND FAILURE LOCK PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
