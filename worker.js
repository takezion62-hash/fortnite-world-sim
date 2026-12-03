let py, initPromise, savedCount=0, savedCompleted=0, initialized=false, loadedMeta=null;
async function init(){
 importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
 py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'});
 const files=['ai.py','division_v12.py','engine.py','editorial.py','autonomous.py','tactics.py','daily_engine.py','format_teams.py','career_mode.py','service.py','initial.json','roster_expansion_07.json'];
 await Promise.all(files.map(async f=>{const resp=await fetch(new URL(f,self.location.href),{cache:'no-cache'});if(!resp.ok)throw Error('Missing '+f);py.FS.writeFile(f,await resp.text());}));
 py.runPython('import sys; sys.path.insert(0,"."); import service,json');
}
function db(){return new Promise((resolve,reject)=>{const r=indexedDB.open('fws05',1);r.onupgradeneeded=()=>r.result.createObjectStore('saves');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('保存領域が別画面で使用中'))})}
async function read(key,connection=null){const d=connection||await db();return new Promise((resolve,reject)=>{const t=d.transaction('saves','readonly');const r=t.objectStore('saves').get(key);r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);t.oncomplete=()=>{if(!connection)d.close()};t.onabort=()=>{if(!connection)d.close();reject(t.error)}})}
function input(blob){py.globals.set('save_blob',blob)}
// V20 manifests reference immutable week blobs. Never overwrite V19 data.
const HEAD='current_v20',CATALOG='generations_v20',KEEP=3;
const manifestKey=id=>'v20-manifest-'+id;
const weekKey=(id,i)=>'v20-week-'+id+'-'+i;
let loadedHead=null,loadedManifest=null;
function reqResult(req){return new Promise((resolve,reject)=>{req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)})}
function sameHead(a,b){return (a?.revision||null)===(b?.revision||null)}
function manifestRef(m){return m?{revision:m.revision,count:m.count,weekKeys:m.weekKeys}:null}
function sameManifest(a,b){if(!a||!b||a.core!==b.core)return false;const {core:ac,...ar}=a,{core:bc,...br}=b;return JSON.stringify(ar)===JSON.stringify(br)}
function validManifest(m,id){return m&&m.version===20&&m.revision===id&&Number.isInteger(m.count)&&m.count>=0&&typeof m.core==='string'&&Array.isArray(m.weekKeys)&&m.weekKeys.length===m.count&&new Set(m.weekKeys).size===m.count&&m.weekKeys.every(k=>typeof k==='string'&&k.startsWith('v20-week-'))}
async function listGenerations(){const list=await read(CATALOG);return Array.isArray(list)?list:[]}
async function autosave(progress=()=>{}){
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
 const next={version:20,revision,count:n,core,weekKeys,...info,created_at:new Date().toISOString()};
 const entry={revision,week:n,day_offset:info.day_offset,total:info.total,event_count:info.event_count,created_at:next.created_at};
 const d=await db();
 // Stage, read back and verify changed records, then atomically publish the pointer.
 // Any quota/verification/conflict failure aborts the entire transaction.
 await new Promise((resolve,reject)=>{
  const tx=d.transaction('saves','readwrite'),st=tx.objectStore('saves');let failure=null;
  const fail=e=>{failure=e;try{tx.abort()}catch(_){}};
  tx.oncomplete=()=>{d.close();resolve()};tx.onabort=tx.onerror=()=>{d.close();reject(failure||tx.error||Error('保存失敗'))};
  (async()=>{try{
   const head=await reqResult(st.get(HEAD));
   if(!sameHead(head,loadedHead))throw Error('別タブでセーブが更新されました。再読み込みしてください');
   if(!head&&loadedMeta){
    const legacy=await reqResult(st.get('current_v19'));
    if(!legacy||legacy.count!==loadedMeta.count||legacy.core!==loadedMeta.core)throw Error('旧形式のセーブが別タブで更新されました');
   }
   const oldList=await reqResult(st.get(CATALOG))||[];
   const oldManifests=[];
   for(const e of oldList){const m=await reqResult(st.get(manifestKey(e.revision)));if(validManifest(m,e.revision))oldManifests.push(manifestRef(m))}
   for(const [key,blob] of chunks)await reqResult(st.put(blob,key));
   await reqResult(st.put(next,manifestKey(revision)));
   progress('保存直後の照合中…');
   const stored=await reqResult(st.get(manifestKey(revision)));
   if(!validManifest(stored,revision)||!sameManifest(stored,next))throw Error('セーブ本体の照合に失敗');
   for(const [key,blob] of chunks)if(await reqResult(st.get(key))!==blob)throw Error('週データの照合に失敗');
   for(const key of weekKeys.slice(0,first)){const k=await reqResult(st.getKey(key));if(k!==key)throw Error('過去の週データが不足')}
   const keep=[entry,...oldList.filter(e=>e.revision!==revision)].slice(0,KEEP);
   const keepIds=new Set(keep.map(e=>e.revision)),keepKeys=new Set(weekKeys);
   for(const m of oldManifests)if(keepIds.has(m.revision))for(const k of m.weekKeys)keepKeys.add(k);
   for(const m of oldManifests)if(!keepIds.has(m.revision)){await reqResult(st.delete(manifestKey(m.revision)));for(const k of m.weekKeys)if(!keepKeys.has(k))await reqResult(st.delete(k))}
   await reqResult(st.put(keep,CATALOG));await reqResult(st.put({revision},HEAD));
  }catch(e){fail(e)}})();
 });
 loadedHead={revision};loadedManifest=manifestRef(next);loadedMeta=null;savedCount=n;savedCompleted=completed;return {verified:true,revision}
}
// One transaction for core and referenced weeks. Explicit restore may choose an older generation.
async function readSnapshot(progress=()=>{},selected=null){
 const d=await db();
 return new Promise((resolve,reject)=>{
  const tx=d.transaction('saves','readonly'),st=tx.objectStore('saves');let failure=null,out={meta:null,legacy:null,head:null,manifest:null};
  const fail=e=>{failure=e;try{tx.abort()}catch(_){}};
  tx.oncomplete=()=>{d.close();resolve(out)};tx.onabort=tx.onerror=()=>{d.close();reject(failure||tx.error||Error('読み込み失敗'))};
  (async()=>{try{
   out.head=await reqResult(st.get(HEAD))||null;
   const id=selected||out.head?.revision;
   if(id){
    const m=await reqResult(st.get(manifestKey(id)));
    if(!validManifest(m,id))throw Error('世代セーブ情報が不正です');
    out.manifest=m;out.meta=m;
   }else{
    out.meta=await reqResult(st.get('current_v19'))||null;
    if(!out.meta){out.legacy=await reqResult(st.get('current'))||null;return}
    if(out.meta.version!==19||!Number.isInteger(out.meta.count)||out.meta.count<0)throw Error('旧セーブ情報が不正です');
   }
   progress('セーブ本体を読み込み中…');input(out.meta.core);py.runPython('service.restore_begin(save_blob)');
   for(let i=0;i<out.meta.count;i++){
    const key=out.manifest?out.manifest.weekKeys[i]:'v19-week-'+i;
    const blob=await reqResult(st.get(key));if(typeof blob!=='string')throw Error('週データ不足 W'+(i+1));
    input(blob);py.runPython(out.meta.count>=4&&i<out.meta.count-1?'service.restore_week(save_blob,True)':'service.restore_week(save_blob)');py.globals.delete?.('save_blob');progress('大会履歴の読み込み '+(i+1)+' / '+out.meta.count+'週');
   }
  }catch(e){try{py.globals.delete?.('save_blob');py.runPython('service.clear_restoring()')}catch(_){};fail(e)}})();
 });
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
 if(meta)result=py.runPython('json.dumps(service.restore_finish(browser=True),ensure_ascii=False)');
 else if(legacy){input(legacy);result=py.runPython('json.dumps(service.load(save_blob,browser=True),ensure_ascii=False)')}
 else result=py.runPython('json.dumps(service.initial(browser=True),ensure_ascii=False)');
 const parsed=JSON.parse(result);markLoaded(snapshot,Boolean(selected));return parsed
}
async function recover(op,progress){
 const snapshot=await readSnapshot(progress);const {meta,legacy}=snapshot;
 if(!meta&&!legacy)throw Error('復旧対象のセーブがありません');
 if(op==='backup'){if(meta)return py.runPython('service.restore_raw()');return legacy}
 const commit=op==='recovery_commit';
 progress('大会履歴から賞金・成績を検証中…');
 let result;
 if(meta)result=py.runPython('json.dumps(service.browser_view(service.restore_recovery('+ (commit?'True':'False') +')),ensure_ascii=False)');
 else{input(legacy);result=py.runPython('json.dumps(service.browser_view(service.recover_candidate(json.loads(save_blob),'+(commit?'True':'False')+')),ensure_ascii=False)')}
 if(commit)markLoaded(snapshot,true);
 return JSON.parse(result)
}
let queue=Promise.resolve();
self.onmessage=({data:m})=>{queue=queue.then(()=>handle(m))};
async function handle(m){try{
 if(!initPromise)initPromise=init();await initPromise;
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
  try{await autosave(progress);result=JSON.parse(py.runPython('json.dumps(service.summary(browser=True),ensure_ascii=False)'))}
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
   result=JSON.parse(py.runPython('json.dumps(service.summary(browser=True),ensure_ascii=False)'));
  }catch(e){initialized=false;try{py.runPython('service.discard_browser_state()')}catch(_){};throw Error('進行を中断しました（'+done+' / '+m.arg+'日分の保存確認済み）。保存済み世代から再開してください: '+String(e))}
 }
 else {
 if(m.op==='reset'||m.op==='import'){savedCount=0;savedCompleted=0;loadedManifest=null}
 if(!initialized&&!['reset','import'].includes(m.op))throw Error('セーブ未読込');
 if(m.op==='export'){result=py.runPython('service.dump()')}
 else {py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));result=JSON.parse(py.runPython('req=json.loads(request_json); json.dumps(service.browser_view(service.dispatch(req["op"],req["arg"])),ensure_ascii=False)'))}
 if(m.op==='reset'||m.op==='import')initialized=true;
 }
 self.postMessage({id:m.id,result});
 }catch(e){self.postMessage({id:m.id,error:String(e)});}}
