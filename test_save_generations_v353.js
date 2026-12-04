const fs=require('fs'),assert=require('assert'),vm=require('vm');
const source=fs.readFileSync('worker.js','utf8');
new vm.Script(source);
let store=new Map(),seq=0,state={week:1,day_offset:1,total:100,event_count:1},blobs=['a'],corrupt=false,quota=false,activeTransactions=0,mutateDuringDecode=false,decodeTrace=[],saveBlob,repackTrace=[],repackQuota=false,mobileTrace=[],failWeek=false;
const context={self:{},console,crypto:{randomUUID:()=>String(++seq)},Date,Math,JSON,Map,Set,Promise,Error,setTimeout,queueMicrotask};
vm.createContext(context);vm.runInContext(source,context);
context.makeDB=()=>({close(){},transaction(name,mode){
 activeTransactions++;let active=true;
 let copy=new Map(store),pending=0,aborted=false,finished=false,timer;
 const tx={error:null,abort(){if(aborted||finished)return;aborted=true;activeTransactions--;clearTimeout(timer);queueMicrotask(()=>tx.onabort?.())},objectStore(){return st}};
 function settle(){clearTimeout(timer);timer=setTimeout(()=>{if(!aborted&&!finished&&!pending){finished=true;activeTransactions--;if(mode==='readwrite')store=copy;tx.oncomplete?.()}},0)}
 function request(fn){if(!active||finished||aborted)throw Error('Attempt to get a record from database without an in-progress transaction');pending++;const req={};queueMicrotask(()=>{if(aborted)return;active=true;try{req.result=fn();req.onsuccess?.()}catch(e){req.error=e;req.onerror?.()}finally{active=false;pending--;settle()}});return req}
 const st={get:k=>request(()=>copy.get(k)),getKey:k=>request(()=>copy.has(k)?k:undefined),put:(v,k)=>request(()=>{if(quota)throw Error('quota');if(repackQuota&&v==='c'){const e=Error('migration quota');e.name='QuotaExceededError';throw e}copy.set(k,corrupt&&k.startsWith('v20-week-')?'bad':v);return k}),delete:k=>request(()=>copy.delete(k))};
 queueMicrotask(()=>{active=false});settle();return tx
}});
context.fakePy={globals:{set(k,v){saveBlob=v},delete(){saveBlob=undefined}},runPython(code){if(code.includes('restore_begin')||code.includes('restore_week')){assert.equal(activeTransactions,0,'Python must run outside IndexedDB transactions');decodeTrace.push([code,saveBlob]);if(mutateDuringDecode){store.set('current_v20',{revision:'other-tab'});mutateDuringDecode=false}return}if(code.includes('clear_restoring')){decodeTrace.push(['cleared']);return}if(code.includes('repack_blob')){assert.equal(activeTransactions,0);repackTrace.push(saveBlob);return saveBlob==='old-long-c'?'c':''}if(code.includes('save_info'))return JSON.stringify(state);if(code.includes('save_core')){mobileTrace.push('core');return 'core-'+state.total}const m=code.match(/save_week\((\d+)\)/);if(m){assert.equal(activeTransactions,0);mobileTrace.push('week-'+m[1]);if(failWeek)throw Error('injected interruption');return blobs[+m[1]]}throw Error(code)}};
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
 // Strict callback-scoped transactions: async request chaining would throw.
 // Read the latest immutable chunks, then an explicitly selected old generation.
 let snapshot=await vm.runInContext('readSnapshot()',context);
 assert.equal(snapshot.meta.revision,'4');assert.deepEqual(decodeTrace.map(x=>x[1]),['core-400','c','e','f']);
 assert.equal(saveBlob,undefined);assert.equal(activeTransactions,0);
 decodeTrace=[];snapshot=await vm.runInContext("readSnapshot(()=>{},'3')",context);
 assert.equal(snapshot.meta.revision,'3');assert.deepEqual(decodeTrace.map(x=>x[1]),['core-300','c','d']);
 decodeTrace=[];mutateDuringDecode=true;
 await assert.rejects(vm.runInContext('readSnapshot()',context),/別タブ/);assert(decodeTrace.some(x=>x[0]==='cleared'));
 assert.equal(activeTransactions,0);store.set('current_v20',{revision:'4'});
 // Missing chunk never yields an accepted partial save.
 const lost=store.get('v20-manifest-4').weekKeys[2],last=store.get(lost);
 store.delete(lost);await assert.rejects(vm.runInContext('readSnapshot()',context),/週データ不足/);store.set(lost,last);
 // V19 and unchunked legacy reads retain compatibility.
 const v20=new Map(store);store=new Map([['current_v19',{version:19,count:2,core:'old-core'}],['v19-week-0','old-a'],['v19-week-1','old-b']]);
 decodeTrace=[];snapshot=await vm.runInContext('readSnapshot()',context);assert.equal(snapshot.meta.version,19);assert.deepEqual(decodeTrace.map(x=>x[1]),['old-core','old-a','old-b']);
 store=new Map([['current','legacy-json']]);snapshot=await vm.runInContext('readSnapshot()',context);assert.equal(snapshot.legacy,'legacy-json');
 store=new Map();snapshot=await vm.runInContext('readSnapshot()',context);assert.equal(snapshot.legacy,null);
 store=v20;
 // Simulate an older manifest and legacy week record; migration must leave
 // older generations' bytes untouched and survive optional quota failure.
 const old=store.get('v20-manifest-4');delete old.compressionCursor;
 const legacyKey=old.weekKeys[0];store.set(legacyKey,'old-long-c');
 vm.runInContext("loadedManifest=manifestRef("+JSON.stringify(old)+");savedCount=3;savedCompleted=2",context);
 repackQuota=true;
 await save();repackQuota=false;
 let latest=store.get('v20-manifest-'+store.get('current_v20').revision);
 assert.equal(latest.compressionCursor,0);
 assert.equal(latest.weekKeys[0],legacyKey);assert.equal(store.get(legacyKey),'old-long-c');
 assert.equal(repackTrace.length,1);
 await save();
 latest=store.get('v20-manifest-'+store.get('current_v20').revision);
 assert.equal(latest.compressionCursor,1);assert.notEqual(latest.weekKeys[0],legacyKey);
 assert.equal(store.get(latest.weekKeys[0]),'c');assert.equal(store.get(legacyKey),'old-long-c');
 assert.equal(repackTrace.length,2);
 assert.equal(activeTransactions,0);assert.equal(saveBlob,undefined);
 // Mobile saves never invoke optional recompression, even with legacy history.
 vm.runInContext('lowMemory=true',context);
 const count=repackTrace.length;
 await save();
 assert.equal(repackTrace.length,count);
 latest=store.get('v20-manifest-'+store.get('current_v20').revision);
 assert.equal(latest.compressionCursor,1);
 assert.equal(activeTransactions,0);
 // A mobile attempt stages and verifies the core before compressing weeks.
 const priorHead=store.get('current_v20').revision;
 const priorCatalog=JSON.stringify(store.get('generations_v20'));
 const priorRecords=new Map(store);
 mobileTrace=[];failWeek=true;
 await assert.rejects(save(),/injected interruption/);failWeek=false;
 assert.equal(store.get('current_v20').revision,priorHead);
 assert.equal(JSON.stringify(store.get('generations_v20')),priorCatalog);
 assert.deepEqual(store,priorRecords);
 assert.deepEqual(mobileTrace,['core','week-2']);
 // A killed tab may leave records; the next attempt must safely remove only
 // that unpublished revision, preserving every retained generation.
 store.set('pending_v20_mobile',{revision:'crashed',keys:['v20-manifest-crashed','v20-week-crashed-0']});
 store.set('v20-manifest-crashed',{core:'orphan'});store.set('v20-week-crashed-0','orphan');
 const stages=[];await vm.runInContext('autosave(v=>recordStage(v))',Object.assign(context,{recordStage:v=>stages.push(v)}));
 assert(!store.has('pending_v20_mobile')&&!store.has('v20-manifest-crashed')&&!store.has('v20-week-crashed-0'));
 assert(stages.indexOf('セーブ本体の照合完了')<stages.indexOf('週データ圧縮 3 / 3週'));
 assert(stages.includes('週データ保存・照合済み 3 / 3週'));
 for(const e of store.get('generations_v20'))for(const k of store.get('v20-manifest-'+e.revision).weekKeys)assert(store.has(k));
 const mobileBefore=new Map(store);
 corrupt=true;await assert.rejects(save(),/照合/);corrupt=false;assert.deepEqual(store,mobileBefore);
 quota=true;await assert.rejects(save(),/quota/);quota=false;assert.deepEqual(store,mobileBefore);
 vm.runInContext('lowMemory=false',context);
 const before=new Map(store);corrupt=true;await assert.rejects(save(),/照合/);corrupt=false;assert.deepEqual(store,before);
 quota=true;await assert.rejects(save(),/quota/);quota=false;assert.deepEqual(store,before);
 store.set('current_v20',{revision:'other-tab'});await assert.rejects(save(),/別タブ/);
 console.log('GENERATION ATOMIC WRITE RETENTION CORRUPTION QUOTA CONFLICT STRICT WEBKIT TRANSACTION RESTORE PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
