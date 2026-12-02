const fs=require('fs'),assert=require('assert'),vm=require('vm');
const source=fs.readFileSync('worker.js','utf8');
new vm.Script(source);
let store=new Map(),seq=0,state={week:1,day_offset:1,total:100,event_count:1},blobs=['a'],corrupt=false,quota=false;
const context={self:{},console,crypto:{randomUUID:()=>String(++seq)},Date,Math,JSON,Map,Set,Promise,Error,setTimeout,queueMicrotask};
vm.createContext(context);vm.runInContext(source,context);
context.makeDB=()=>({close(){},transaction(){
 let copy=new Map(store),pending=0,aborted=false,finished=false,timer;
 const tx={error:null,abort(){if(aborted||finished)return;aborted=true;clearTimeout(timer);queueMicrotask(()=>tx.onabort?.())},objectStore(){return st}};
 function settle(){clearTimeout(timer);timer=setTimeout(()=>{if(!aborted&&!finished&&!pending){finished=true;store=copy;tx.oncomplete?.()}},0)}
 function request(fn){pending++;const req={};queueMicrotask(()=>{if(aborted)return;try{req.result=fn();req.onsuccess?.()}catch(e){req.error=e;req.onerror?.()}finally{pending--;settle()}});return req}
 const st={get:k=>request(()=>copy.get(k)),getKey:k=>request(()=>copy.has(k)?k:undefined),put:(v,k)=>request(()=>{if(quota)throw Error('quota');copy.set(k,corrupt&&k.startsWith('v20-week-')?'bad':v);return k}),delete:k=>request(()=>copy.delete(k))};
 settle();return tx
}});
context.fakePy={runPython(code){if(code.includes('save_info'))return JSON.stringify(state);if(code.includes('save_core'))return 'core-'+state.total;const m=code.match(/save_week\((\d+)\)/);if(m)return blobs[+m[1]];throw Error(code)}};
vm.runInContext('db=async()=>makeDB();py=fakePy',context);
const save=()=>vm.runInContext('autosave()',context);
(async()=>{
 await save();assert.equal(store.get('current_v20').revision,'1');
 state={week:1,day_offset:2,total:200,event_count:2};blobs=['b'];await save();
 state={week:2,day_offset:1,total:300,event_count:3};blobs=['c','d'];await save();
 const three=store.get('v20-manifest-3');assert.equal(three.weekKeys.length,2);
 state={week:3,day_offset:1,total:400,event_count:4};blobs=['c','e','f'];await save();
 assert.deepEqual(Array.from(store.get('generations_v20'),x=>x.revision),['4','3','2']);assert(!store.has('v20-manifest-1'));
 for(const e of store.get('generations_v20'))for(const k of store.get('v20-manifest-'+e.revision).weekKeys)assert(store.has(k));
 const before=new Map(store);corrupt=true;await assert.rejects(save(),/照合/);corrupt=false;assert.deepEqual(store,before);
 quota=true;await assert.rejects(save(),/quota/);quota=false;assert.deepEqual(store,before);
 store.set('current_v20',{revision:'other-tab'});await assert.rejects(save(),/別タブ/);
 console.log('GENERATION ATOMIC WRITE RETENTION CORRUPTION QUOTA CONFLICT PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
