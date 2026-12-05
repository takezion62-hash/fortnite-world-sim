let py, initPromise, savedCount=0, savedCompleted=0, initialized=false, loadedMeta=null;
async function init(){
 importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
 py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'});
 const files=['ai.py','division_v12.py','engine.py','editorial.py','autonomous.py','tactics.py','daily_engine.py','format_teams.py','career_mode.py','service.py','roster_expansion_07.json'];
 await Promise.all(files.map(async f=>{const resp=await fetch(new URL(f,self.location.href),{cache:'no-cache'});if(!resp.ok)throw Error('Missing '+f);py.FS.writeFile(f,new Uint8Array(await resp.arrayBuffer()));}));
 py.runPython('import sys; sys.path.insert(0,"."); import service,json');
}
// New game seed is unnecessary when loading a saved game. Fetch once on demand.
let initialReady=false;
async function ensureInitial(){
 if(initialReady)return;
 const resp=await fetch(new URL('initial.json',self.location.href),{cache:'no-cache'});
 if(!resp.ok)throw Error('Missing initial.json');
 py.FS.writeFile('initial.json',new Uint8Array(await resp.arrayBuffer()));initialReady=true;
}
function db(){return new Promise((resolve,reject)=>{const r=indexedDB.open('fws05',1);r.onupgradeneeded=()=>r.result.createObjectStore('saves');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('保存領域が別画面で使用中'))})}
async function read(key,connection=null){
 const d=connection||await db();
 return new Promise((resolve,reject)=>{
  let t,result,closed=false;
  const finish=(error)=>{if(closed)return;closed=true;if(!connection)d.close();if(error)reject(error);else resolve(result)};
  try{
   t=d.transaction('saves','readonly');
   t.oncomplete=()=>finish();
   t.onabort=t.onerror=()=>finish(t.error||Error('保存領域の読み込み失敗'));
   const r=t.objectStore('saves').get(key);
   r.onsuccess=()=>{result=r.result};
   r.onerror=()=>finish(r.error||Error('保存領域の読み込み失敗'));
  }catch(e){finish(e)}
 });
}
function input(blob){py.globals.set('save_blob',blob)}
// V20 manifests reference immutable week blobs. Never overwrite V19 data.
const HEAD='current_v20',CATALOG='generations_v20',KEEP=3;
const manifestKey=id=>'v20-manifest-'+id;
const weekKey=(id,i)=>'v20-week-'+id+'-'+i;
let loadedHead=null,loadedManifest=null;
// Conservative mobile profile. Never run optional historical maintenance on
// a memory-constrained device while also retaining a live simulation state.
let lowMemory=false,pagedView=false;
// Safari/WebKit may deactivate an IndexedDB transaction as soon as its
// request callback returns. Advance the generator synchronously INSIDE
// each success callback, never through an awaited Promise continuation.
function transactionSteps(d,mode,steps){
 return new Promise((resolve,reject)=>{
  let tx,failure=null,finished=false,value;
  try{
   tx=d.transaction('saves',mode);
   const iterator=steps(tx.objectStore('saves'));
   const fail=e=>{failure=e;try{tx.abort()}catch(_){reject(e)}};
   tx.oncomplete=()=>{if(!finished||failure)reject(failure||Error('保存取引が途中で終了しました'));else resolve(value)};
   tx.onabort=tx.onerror=()=>reject(failure||tx.error||Error('保存取引に失敗しました'));
   function step(input){
    try{
     const next=iterator.next(input);
     if(next.done){finished=true;value=next.value;return}
     const req=next.value;
     req.onsuccess=()=>step(req.result);
     req.onerror=()=>fail(req.error||Error('保存取引に失敗しました'));
    }catch(e){fail(e)}
   }
   step();
  }catch(e){try{tx?.abort()}catch(_){};reject(e)}
 });
}
function sameHead(a,b){return (a?.revision||null)===(b?.revision||null)}
function manifestRef(m){return m?{revision:m.revision,count:m.count,weekKeys:m.weekKeys,compressionCursor:m.compressionCursor??0}:null}
function sameManifest(a,b){if(!a||!b||a.core!==b.core)return false;const {core:ac,...ar}=a,{core:bc,...br}=b;return JSON.stringify(ar)===JSON.stringify(br)}
function validManifest(m,id){return m&&m.version===20&&m.revision===id&&Number.isInteger(m.count)&&m.count>=0&&typeof m.core==='string'&&Array.isArray(m.weekKeys)&&m.weekKeys.length===m.count&&new Set(m.weekKeys).size===m.count&&m.weekKeys.every(k=>typeof k==='string'&&k.startsWith('v20-week-'))&&(m.compressionCursor===undefined||(Number.isInteger(m.compressionCursor)&&m.compressionCursor>=0&&m.compressionCursor<=m.count))}
async function listGenerations(){const list=await read(CATALOG);return Array.isArray(list)?list:[]}
// Mobile staging uses the existing V20 records and a separate uncommitted
// lease. No staged generation becomes visible until the final small transaction.
const MOBILE_STAGE='pending_v20_mobile';
async function autosaveMobile(progress){
 const info=JSON.parse(py.runPython('json.dumps(service.save_info())'));
 const n=info.week,completed=n-Number(Boolean(info.day_offset));
 const revision=crypto.randomUUID?crypto.randomUUID():Date.now()+'-'+Math.random();
 const previous=loadedManifest,first=previous?Math.max(0,Math.min(savedCount,savedCompleted,n)):0;
 const keys=previous?previous.weekKeys.slice(0,first):[];
 for(let i=first;i<n;i++)keys.push(weekKey(revision,i));
 const nextRef={revision,count:n,weekKeys:keys,compressionCursor:Math.min(previous?.compressionCursor??0,first)};
 const entry={revision,week:n,day_offset:info.day_offset,total:info.total,event_count:info.event_count,created_at:new Date().toISOString()};
 const staged=[manifestKey(revision),...keys.slice(first)];
 const d=await db();
 // The stage is superseded by another mobile writer, never by its partial data.
 function* checkHead(st){
  const head=yield st.get(HEAD);
  if(!sameHead(head,loadedHead))throw Error('別タブでセーブが更新されました。再読み込みしてください');
 }
 function* checkLegacy(st){
  if(!loadedHead&&loadedMeta){
   const legacy=yield st.get('current_v19');
   if(!legacy||legacy.count!==loadedMeta.count||legacy.core!==loadedMeta.core)throw Error('旧形式のセーブが別タブで更新されました');
  }
 }
 function* checkStage(st){
  yield* checkHead(st);
  const stage=yield st.get(MOBILE_STAGE);
  if(stage?.revision!==revision)throw Error('別タブで保存が開始されました。再読み込みしてください');
 }
 function* removeStage(st,stage){
  if(!stage||typeof stage.revision!=='string'||!Array.isArray(stage.keys))return;
  const head=yield st.get(HEAD),catalog=(yield st.get(CATALOG))||[];
  if(head?.revision===stage.revision||catalog.some(x=>x.revision===stage.revision))return;
  for(const key of stage.keys){
   if(key===manifestKey(stage.revision)||(typeof key==='string'&&key.startsWith('v20-week-'+stage.revision+'-')&&/^\d+$/.test(key.slice(('v20-week-'+stage.revision+'-').length))))yield st.delete(key);
  }
 }
 async function putVerified(key,value,manifest=false){
  await transactionSteps(d,'readwrite',function*(st){
   yield* checkStage(st);
   yield st.put(value,key);
   const stored=yield st.get(key);
   if(manifest?(!validManifest(stored,revision)||!sameManifest(stored,value)):stored!==value)throw Error('保存データの照合に失敗');
  });
 }
 try{
  progress('分割保存の準備中…');
  await transactionSteps(d,'readwrite',function*(st){
   yield* checkHead(st);yield* checkLegacy(st);
   yield* removeStage(st,yield st.get(MOBILE_STAGE));
   yield st.put({revision,keys:staged},MOBILE_STAGE);
  });
  // Scope the large core and each week separately. Python compression is
  // outside IndexedDB transactions; release each JS value before the next.
  progress('セーブ本体を圧縮中…');
  {
   const core=py.runPython('service.save_core()');
   progress('セーブ本体を個別保存中…');
   await putVerified(staged[0],{version:20,...nextRef,core,...info,created_at:entry.created_at},true);
  }
  progress('セーブ本体の照合完了');
  for(let i=first;i<n;i++){
   progress('週データ圧縮 '+(i+1)+' / '+n+'週');
   await putVerified(keys[i],py.runPython('service.save_week('+i+')'));
   progress('週データ保存・照合済み '+(i+1)+' / '+n+'週');
  }
  progress('保存済みデータの存在確認・確定中…');
  await transactionSteps(d,'readwrite',function*(st){
   yield* checkStage(st);yield* checkLegacy(st);
   for(const key of [staged[0],...keys])if((yield st.getKey(key))!==key)throw Error('保存データが不足');
   const oldList=(yield st.get(CATALOG))||[];
   const keep=[entry,...oldList.filter(e=>e.revision!==revision)].slice(0,KEEP);
   const keepIds=new Set(keep.map(e=>e.revision)),keepKeys=new Set(keys),oldRefs=[];
   // Only keep small references, never an array of cloned manifest cores.
   for(const e of oldList){
    const m=yield st.get(manifestKey(e.revision));
    if(validManifest(m,e.revision))oldRefs.push(manifestRef(m));
   }
   for(const m of oldRefs)if(keepIds.has(m.revision))for(const k of m.weekKeys)keepKeys.add(k);
   for(const m of oldRefs)if(!keepIds.has(m.revision)){yield st.delete(manifestKey(m.revision));for(const k of m.weekKeys)if(!keepKeys.has(k))yield st.delete(k)}
   yield st.put(keep,CATALOG);yield st.put({revision},HEAD);yield st.delete(MOBILE_STAGE);
  });
 }catch(e){
  // A failed/crashed attempt never changes HEAD. If a newer writer owns the
  // lease, do not touch it. A crash is cleaned up by the next mobile attempt.
  try{await transactionSteps(d,'readwrite',function*(st){
   const stage=yield st.get(MOBILE_STAGE);
   if(stage?.revision===revision){yield* removeStage(st,stage);yield st.delete(MOBILE_STAGE)}
  })}catch(_){}
  throw e;
 }finally{d.close()}
 loadedHead={revision};loadedManifest=nextRef;loadedMeta=null;savedCount=n;savedCompleted=completed;
 return {verified:true,revision};
}
async function autosave(progress=()=>{}){
 if(lowMemory)return autosaveMobile(progress);
 // In-memory state has already passed full or incremental engine validation.
 const info=JSON.parse(py.runPython('json.dumps(service.save_info())'));
 const n=info.week,completed=n-Number(Boolean(info.day_offset));
 const revision=crypto.randomUUID?crypto.randomUUID():Date.now()+'-'+Math.random();
 const previous=loadedManifest;
 // Reuse only immutable earlier weeks from a validated V20 generation.
 const first=previous?Math.max(0,Math.min(savedCount,savedCompleted,n)):0;
 const weekKeys=previous?previous.weekKeys.slice(0,first):[],chunks=[];
 progress('セーブ本体を圧縮中…');
 const core=py.runPython('service.save_core()');
 for(let i=first;i<n;i++){const key=weekKey(revision,i);weekKeys.push(key);chunks.push([key,py.runPython('service.save_week('+i+')')]);progress('保存データ準備 '+(i+1)+' / '+n+'週')}
 // At most one legacy immutable week per save. Read/decompress outside the
 // IndexedDB write transaction. Old generations keep their original records.
 let cursor=Math.min(previous?.compressionCursor??0,first),migration=null;
 if(!lowMemory&&cursor<first){
  const index=cursor,key=weekKeys[index];
  try{
   progress('過去の週データを圧縮中 W'+(index+1)+' / '+first);
   const old=await read(key);
   if(typeof old!=='string')throw Error('過去の週データが不足');
   input(old);
   let smaller;
   try{smaller=py.runPython('service.repack_blob(save_blob)')}finally{py.globals.delete?.('save_blob')}
   if(typeof smaller!=='string')throw Error('圧縮結果が不正');
   if(smaller&&smaller.length<old.length)migration={index,key,newKey:weekKey(revision,index),blob:smaller};
   cursor++;
  }catch(e){
   // Compression is optional; don't prevent a normal checkpoint. The
   // transaction below still checks all referenced records before commit.
   progress('過去履歴の圧縮を見送り、通常保存を継続…');
  }
 }
 // Mobile level-1 chunks are eligible for later desktop recompression.
 // Never mark unprocessed chunks as migrated.
 const baseCursor=lowMemory?cursor:cursor>=first?n:cursor;
 const entry={revision,week:n,day_offset:info.day_offset,total:info.total,event_count:info.event_count,created_at:new Date().toISOString()};
 const d=await db();
 // Stage, read back and verify changed records, then atomically publish the pointer.
 // Any quota/verification/conflict failure aborts the entire transaction.
 async function publish(migrate){
  const keys=weekKeys.slice(),writes=chunks.slice();
  let compressionCursor=baseCursor;
  if(migration){
   if(migrate){keys[migration.index]=migration.newKey;writes.push([migration.newKey,migration.blob])}
   else compressionCursor=migration.index; // retry later if optional write exceeds quota
  }
  const next={version:20,revision,count:n,core,weekKeys:keys,...info,compressionCursor,created_at:entry.created_at};
  await transactionSteps(d,'readwrite',function*(st){
   const head=yield (st.get(HEAD));
   if(!sameHead(head,loadedHead))throw Error('別タブでセーブが更新されました。再読み込みしてください');
   if(!head&&loadedMeta){
    const legacy=yield (st.get('current_v19'));
    if(!legacy||legacy.count!==loadedMeta.count||legacy.core!==loadedMeta.core)throw Error('旧形式のセーブが別タブで更新されました');
   }
   const oldList=(yield st.get(CATALOG))||[];
   const oldManifests=[];
   for(const e of oldList){const m=yield (st.get(manifestKey(e.revision)));if(validManifest(m,e.revision))oldManifests.push(manifestRef(m))}
   for(const [key,blob] of writes)yield (st.put(blob,key));
   yield (st.put(next,manifestKey(revision)));
   progress('保存直後の照合中…');
   // Release the large cloned core before reading each changed week.
   {const stored=yield (st.get(manifestKey(revision)));
    if(!validManifest(stored,revision)||!sameManifest(stored,next))throw Error('セーブ本体の照合に失敗');}
   for(const [key,blob] of writes)if((yield st.get(key))!==blob)throw Error('週データの照合に失敗');
   for(const key of keys.slice(0,first)){const k=yield (st.getKey(key));if(k!==key)throw Error('過去の週データが不足')}
   const keep=[entry,...oldList.filter(e=>e.revision!==revision)].slice(0,KEEP);
   const keepIds=new Set(keep.map(e=>e.revision)),keepKeys=new Set(keys);
   for(const m of oldManifests)if(keepIds.has(m.revision))for(const k of m.weekKeys)keepKeys.add(k);
   for(const m of oldManifests)if(!keepIds.has(m.revision)){yield (st.delete(manifestKey(m.revision)));for(const k of m.weekKeys)if(!keepKeys.has(k))yield (st.delete(k))}
   yield (st.put(keep,CATALOG));yield (st.put({revision},HEAD));
  });
  return next;
 }
 let next;
 try{
  try{next=await publish(Boolean(migration))}
  catch(e){
   if(!migration||e?.name!=='QuotaExceededError')throw e;
   progress('過去履歴の圧縮を見送り、通常保存を再試行…');
   next=await publish(false);
  }
 }finally{d.close()}
 loadedHead={revision};loadedManifest=manifestRef(next);loadedMeta=null;savedCount=n;savedCompleted=completed;return {verified:true,revision}
}
// Read each immutable record in its own short transaction. Decompression
// happens only AFTER transaction completion, not while IndexedDB is active.
// Check the generation pointer again before accepting the assembled snapshot.
// A concurrent writer can delete old chunks; fail closed rather than mix saves.
async function readSnapshot(progress=()=>{},selected=null){
 const d=await db();
 const out={meta:null,legacy:null,head:null,manifest:null};
 const get=key=>read(key,d);
 try{
  out.head=await get(HEAD)||null;
  const id=selected||out.head?.revision;
  if(id){
   const m=await get(manifestKey(id));
   if(!validManifest(m,id))throw Error('世代セーブ情報が不正です');
   out.manifest=m;out.meta=m;
  }else{
   out.meta=await get('current_v19')||null;
   if(!out.meta)out.legacy=await get('current')||null;
   else if(out.meta.version!==19||!Number.isInteger(out.meta.count)||out.meta.count<0||typeof out.meta.core!=='string')throw Error('旧セーブ情報が不正です');
  }
  if(out.meta){
   progress('セーブ本体を読み込み中…');
   input(out.meta.core);try{py.runPython('service.restore_begin(save_blob)')}finally{py.globals.delete?.('save_blob')}
   for(let i=0;i<out.meta.count;i++){
    const key=out.manifest?out.manifest.weekKeys[i]:'v19-week-'+i;
    const blob=await get(key);if(typeof blob!=='string')throw Error('週データ不足 W'+(i+1));
    input(blob);try{py.runPython(out.meta.count>=4&&i<out.meta.count-1?'service.restore_week(save_blob,True)':'service.restore_week(save_blob)')}finally{py.globals.delete?.('save_blob')}
    progress('大会履歴の読み込み '+(i+1)+' / '+out.meta.count+'週');
   }
  }
  // One final short read-only transaction, synchronous request chaining.
  // Validate both the head and selected manifest (even for explicit rollback).
  await transactionSteps(d,'readonly',function*(st){
   const head=(yield st.get(HEAD))||null;
   if(!sameHead(head,out.head))throw Error('読み込み中に別タブでセーブが更新されました。再読み込みしてください');
   if(out.manifest){
    const m=yield st.get(manifestKey(id));
    if(!validManifest(m,id)||!sameManifest(m,out.manifest))throw Error('読み込み中に世代セーブが変更されました。再読み込みしてください');
   }else{
    const meta=(yield st.get('current_v19'))||null;
    if(out.meta){if(!meta||meta.version!==19||meta.count!==out.meta.count||meta.core!==out.meta.core)throw Error('読み込み中に旧セーブが変更されました。再読み込みしてください')}
    else if(meta||((yield st.get('current'))||null)!==out.legacy)throw Error('読み込み中に旧セーブが変更されました。再読み込みしてください');
   }
  });
  return out;
 }catch(e){
  // A previous per-blob finally may already have deleted save_blob. Missing
  // temporary bindings must never prevent clearing a failed partial restore.
  try{py.globals.delete?.('save_blob')}catch(_){}
  try{py.runPython('service.clear_restoring()')}catch(_){}
  throw e
 }
 finally{d.close()}
}
function markLoaded(snapshot,forceRewrite=false){
 loadedHead=snapshot.head;loadedMeta=snapshot.meta?.version===19?snapshot.meta:null;
 loadedManifest=forceRewrite?null:manifestRef(snapshot.manifest);
 savedCount=loadedManifest?.count||0;savedCompleted=Math.max(0,savedCount-1);
 initialized=true;
}
async function restore(progress,selected=null){
 const snapshot=await readSnapshot(progress,selected);const {meta,legacy}=snapshot;let result;
 progress('保存内容と大会記録を照合中…');
 if(meta||legacy){
  // Python runs synchronously inside this worker. Calling the JS callback from
  // each audited week sends genuine progress to the independent main-thread watchdog.
  py.globals.set('restore_progress',progress);
  try{
   if(meta)result=py.runPython(pagedView?"json.dumps(service.restore_finish(browser='paged',progress=restore_progress),ensure_ascii=False)":'json.dumps(service.restore_finish(browser=True,progress=restore_progress),ensure_ascii=False)');
   else{
    input(legacy);
    try{result=py.runPython(pagedView?"json.dumps(service.load(save_blob,browser='paged',progress=restore_progress),ensure_ascii=False)":'json.dumps(service.load(save_blob,browser=True,progress=restore_progress),ensure_ascii=False)')}
    finally{py.globals.delete?.('save_blob')}
   }
  }finally{py.globals.delete?.('restore_progress')}
 }
 else {await ensureInitial();result=py.runPython(pagedView?"json.dumps(service.initial(browser='paged'),ensure_ascii=False)":'json.dumps(service.initial(browser=True),ensure_ascii=False)');}
 const parsed=JSON.parse(result);markLoaded(snapshot,Boolean(selected));return parsed
}
async function recover(op,progress){
 const snapshot=await readSnapshot(progress);const {meta,legacy}=snapshot;
 if(!meta&&!legacy)throw Error('復旧対象のセーブがありません');
 if(op==='backup'){if(meta)return py.runPython('service.restore_raw()');return legacy}
 const commit=op==='recovery_commit';
 progress('大会履歴から賞金・成績を検証中…');
 let result;
 if(meta)result=py.runPython('json.dumps(service.browser_view(service.restore_recovery('+ (commit?'True':'False') + (pagedView?",browser='paged'":"") +')),ensure_ascii=False)');
 else{input(legacy);result=py.runPython('json.dumps(service.browser_view(service.recover_candidate(json.loads(save_blob),'+(commit?'True':'False')+(pagedView?",browser='paged'":"")+')),ensure_ascii=False)')}
 if(commit)markLoaded(snapshot,true);
 return JSON.parse(result)
}
let queue=Promise.resolve();
self.onmessage=({data:m})=>{queue=queue.then(()=>handle(m))};
async function handle(m){try{
 if(!initPromise)initPromise=init();await initPromise;
 if(m.pagedView===true)pagedView=true;
 if(m.lowMemory===true&&!lowMemory){lowMemory=true;py.runPython('service.SAVE_GZIP_LEVEL=1')}
 let result;
 const progress=v=>self.postMessage({id:m.id,progress:v});
 if(m.op==='restore')result=await restore(progress);
 else if(['backup','recovery_preview','recovery_commit'].includes(m.op))result=await recover(m.op,progress);
 else if(m.op==='generations')result=await listGenerations();
 else if(m.op==='restore_generation'){if(typeof m.arg!=='string'||!(await listGenerations()).some(x=>x.revision===m.arg))throw Error('世代が見つかりません');result=await restore(progress,m.arg);await autosave(progress)}
 else if(m.op==='autosave'){if(!initialized)throw Error('セーブ未読込');result=await autosave(progress)}
 else if(['career_create','career_plan','career_delete'].includes(m.op)){
  if(!initialized)throw Error('セーブ未読込');
  py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));
  // Both career commands validate their input before mutation; persist before returning UI state.
  py.runPython('req=json.loads(request_json); service.career_command(req["op"],req["arg"],browser=True)');
  try{await autosave(progress);result=JSON.parse(py.runPython(pagedView?"json.dumps(service.page_view('base'),ensure_ascii=False)":'json.dumps(service.summary(browser=True),ensure_ascii=False)'))}
  catch(e){initialized=false;try{py.runPython('service.discard_browser_state()')}catch(_){};throw Error('育成設定の保存を確認できません。再読み込みしてください: '+String(e))}
 }
 else if(m.op==='advance_days'){
  if(!initialized)throw Error('セーブ未読込');if(!Number.isInteger(m.arg)||m.arg<1||m.arg>84)throw Error('進行日数が不正');
  // Bound each in-place simulation, audit and save to a single week at most.
  // Align long requests to week boundaries so completed chunks can be reused.
  // No intermediate full roster/overview transfer; only verified checkpoints.
  let done=0;
  try{
   let offset=m.arg>7?py.runPython('service.state["day_offset"]'):0;
   if(!Number.isInteger(offset)||offset<0||offset>6)throw Error('進行日付が不正です');
   while(done<m.arg){
    const batch=Math.min(m.arg-done,7-offset);
    const end=done+batch;
    progress('進行 '+done+' / '+m.arg+'日 · 次の'+batch+'日を処理中…');
    py.runPython('service.advance_days_browser('+batch+')');
    await autosave(v=>progress('進行 '+done+' / '+m.arg+'日保存済み · '+v));
    done=end;offset=0;
    progress('進行 '+done+' / '+m.arg+'日 · 保存確認済み');
   }
   progress('保存完了・表示データを準備中…');
   result=JSON.parse(py.runPython(pagedView?"json.dumps(service.page_view('base'),ensure_ascii=False)":'json.dumps(service.summary(browser=True),ensure_ascii=False)'));
  }catch(e){initialized=false;try{py.runPython('service.discard_browser_state()')}catch(_){};throw Error('進行を中断しました（'+done+' / '+m.arg+'日分の保存確認済み）。保存済み世代から再開してください: '+String(e))}
 }
 else {
 if(m.op==='reset')await ensureInitial();
 if(m.op==='reset'||m.op==='import'){savedCount=0;savedCompleted=0;loadedManifest=null}
 if(!initialized&&!['reset','import'].includes(m.op))throw Error('セーブ未読込');
 if(m.op==='export'){result=py.runPython('service.dump()')}
 else {py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));try{result=JSON.parse(py.runPython(pagedView?'json.dumps(service.page_dispatch(json.loads(request_json)),ensure_ascii=False)':'req=json.loads(request_json); json.dumps(service.browser_view(service.dispatch(req["op"],req["arg"])),ensure_ascii=False)'))}finally{py.globals.delete?.('request_json')}}
 if(m.op==='reset'||m.op==='import')initialized=true;
 }
 self.postMessage({id:m.id,result});
 }catch(e){self.postMessage({id:m.id,error:String(e)});}}
