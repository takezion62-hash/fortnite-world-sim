const fs=require('fs'),assert=require('assert'),vm=require('vm');
const worker=fs.readFileSync('worker.js','utf8'),html=fs.readFileSync('index.html','utf8');
new vm.Script(worker);new vm.Script(html.match(/<script>([\s\S]*?)<\/script>/)[1]);
async function scenario(days,offset,failAt=0){
 const trace=[],messages=[];let advanced=0,saved=0,attempt=0;
 const ctx={self:{postMessage:m=>messages.push(m)},console,JSON,Math,Number,Promise,Error,trace,save:async progress=>{
  trace.push('save');attempt++;
  if(attempt===failAt)throw Error('simulated quota');
  saved=advanced;progress('verification');
 },fakePy:{runPython(code){
  if(code==='service.state["day_offset"]')return offset;
  const m=code.match(/^service\.advance_days_browser\((\d+)\)$/);
  if(m){advanced+=+m[1];trace.push(+m[1]);return}
  if(code.includes('summary(browser=True)')){trace.push('summary');return '{"roster":[]}'}
  if(code.includes('discard_browser_state')){trace.push('discard');return}
  throw Error(code)
 }}};
 vm.createContext(ctx);vm.runInContext(worker,ctx);
 vm.runInContext('py=fakePy;initPromise=Promise.resolve();initialized=true;autosave=save',ctx);
 await vm.runInContext('handle({id:1,op:"advance_days",arg:'+days+'})',ctx);
 return {trace,messages,advanced,saved,initialized:vm.runInContext('initialized',ctx)}
}
(async()=>{
 let r=await scenario(84,0);
 assert.deepEqual(r.trace,[...Array.from({length:12},()=>[7,'save']).flat(),'summary']);
 assert.equal(r.saved,84);assert(r.messages.some(m=>m.progress?.includes('84 / 84日')));
 assert(r.messages.at(-1).result);
 r=await scenario(84,3);const batches=r.trace.filter(x=>typeof x==='number');
 assert.equal(batches[0],4);assert.equal(batches.at(-1),3);assert(batches.every(n=>n<=7));
 assert.equal(batches.reduce((a,b)=>a+b,0),84);assert.equal(r.saved,84);
 r=await scenario(84,0,3);
 assert.deepEqual(r.trace,[7,'save',7,'save',7,'save','discard']);
 assert.equal(r.saved,14);assert.equal(r.advanced,21);assert.equal(r.initialized,false);
 assert(r.messages.at(-1).error.includes('14 / 84日'));
 r=await scenario(1,0);assert.deepEqual(r.trace,[1,'save','summary']);
 r=await scenario(28,6);assert.equal(r.saved,28);assert.equal(r.trace.filter(x=>typeof x==='number')[0],1);
 assert(html.includes('worker.js?v=532'));
 console.log('CHECKPOINT 84-DAY BATCH LIMIT WEEK ALIGNMENT PARTIAL FAILURE PROGRESS PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
