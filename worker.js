let py, initPromise, savedCount=0, savedCompleted=0, initialized=false, loadedMeta=null;
async function init(){
 importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
 py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'});
 const files=['ai.py','division_v12.py','engine.py','editorial.py','autonomous.py','tactics.py','daily_engine.py','service.py','initial.json','roster_expansion_07.json'];
 await Promise.all(files.map(async f=>{const resp=await fetch(new URL(f,self.location.href),{cache:'no-cache'});if(!resp.ok)throw Error('Missing '+f);py.FS.writeFile(f,await resp.text());}));
 py.runPython('import sys; sys.path.insert(0,"."); import service,json');
}
function db(){return new Promise((resolve,reject)=>{const r=indexedDB.open('fws05',1);r.onupgradeneeded=()=>r.result.createObjectStore('saves');r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);r.onblocked=()=>reject(Error('保存領域が別画面で使用中'))})}
async function read(key,connection=null){const d=connection||await db();return new Promise((resolve,reject)=>{const t=d.transaction('saves','readonly');const r=t.objectStore('saves').get(key);r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);t.oncomplete=()=>{if(!connection)d.close()};t.onabort=()=>{if(!connection)d.close();reject(t.error)}})}
function input(blob){py.globals.set('save_blob',blob)}
async function autosave(){
 const n=py.runPython("len(service.state['weeks'])");
 const completed=py.runPython("service.state['week']-int(bool(service.state.get('day_offset',0)))");
 const core=py.runPython('service.save_core()');const chunks=[];
 // Rewrite the most recent stored week as an additional safety margin.
 for(let i=Math.max(0,Math.min(savedCount-1,savedCompleted));i<n;i++)chunks.push([i,py.runPython('service.save_week('+i+')')]);
 const d=await db(),revision=crypto.randomUUID?crypto.randomUUID():Date.now()+'-'+Math.random();
 const nextMeta={version:19,count:n,core,revision};
 await new Promise((resolve,reject)=>{const t=d.transaction('saves','readwrite'),st=t.objectStore('saves');let conflict=false;
 const q=st.get('current_v19');
 q.onsuccess=()=>{const actual=q.result||null;
  const same=loadedMeta===null?actual===null:actual!==null&&(loadedMeta.revision?actual.revision===loadedMeta.revision:actual.count===loadedMeta.count&&actual.core===loadedMeta.core);
  if(!same){conflict=true;t.abort();return}
  for(const [i,blob] of chunks)st.put(blob,'v19-week-'+i);
  for(let i=n;i<(actual?.count||0);i++)st.delete('v19-week-'+i);
  st.put(nextMeta,'current_v19');
 };
 t.oncomplete=()=>{d.close();resolve()};t.onerror=t.onabort=()=>{d.close();reject(conflict?Error('別タブでセーブが更新されました。JSONを書き出して再読込してください'):t.error||Error('保存失敗'))}});
 loadedMeta=nextMeta;
 savedCount=n;savedCompleted=completed;return true
}
// A single read transaction prevents pairing one tab's core with another tab's weeks.
async function readSnapshot(progress=()=>{}){
 const d=await db();
 return new Promise((resolve,reject)=>{
  const t=d.transaction('saves','readonly'),st=t.objectStore('saves');let meta=null,legacy=null,error=null;
  const fail=e=>{error=e;try{t.abort()}catch(_){}};
  t.oncomplete=()=>{d.close();resolve({meta,legacy})};
  t.onerror=t.onabort=()=>{d.close();reject(error||t.error||Error('保存データ読み込み失敗'))};
  const first=st.get('current_v19');
  first.onsuccess=()=>{try{
   meta=first.result||null;
   if(!meta){const q=st.get('current');q.onsuccess=()=>{legacy=q.result||null};return}
   if(meta.version!==19||!Number.isInteger(meta.count)||meta.count<0)throw Error('セーブ情報が不正です');
   progress('セーブ本体を読み込み中…');input(meta.core);py.runPython('service.restore_begin(save_blob)');
   const next=i=>{if(i>=meta.count)return;const q=st.get('v19-week-'+i);q.onsuccess=()=>{try{if(typeof q.result!=='string')throw Error('週データ不足 W'+(i+1));input(q.result);py.runPython('service.restore_week(save_blob)');progress('大会履歴の読み込み '+(i+1)+' / '+meta.count+'週');next(i+1)}catch(e){fail(e)}}};
   next(0);
  }catch(e){fail(e)}};
 });
}
function markLoaded(meta){
 loadedMeta=meta;savedCount=meta?.count||0;
 savedCompleted=Math.max(0,savedCount-1); // Conservatively rewrite the latest stored week on first save.
 initialized=true;
}
async function restore(progress){
 const {meta,legacy}=await readSnapshot(progress);let result;
 progress('保存内容と大会記録を照合中…');
 if(meta)result=py.runPython('json.dumps(service.browser_view(service.restore_finish()),ensure_ascii=False)');
 else if(legacy){input(legacy);result=py.runPython('json.dumps(service.browser_view(service.load(save_blob)),ensure_ascii=False)')}
 else result=py.runPython('json.dumps(service.browser_view(service.initial()),ensure_ascii=False)');
 markLoaded(meta);return JSON.parse(result)
}
async function recover(op,progress){
 const {meta,legacy}=await readSnapshot(progress);
 if(!meta&&!legacy)throw Error('復旧対象のセーブがありません');
 if(op==='backup'){if(meta)return py.runPython('service.restore_raw()');return legacy}
 const commit=op==='recovery_commit';
 progress('大会履歴から賞金・成績を検証中…');
 let result;
 if(meta)result=py.runPython('json.dumps(service.browser_view(service.restore_recovery('+ (commit?'True':'False') +')),ensure_ascii=False)');
 else{input(legacy);result=py.runPython('json.dumps(service.browser_view(service.recover_candidate(json.loads(save_blob),'+(commit?'True':'False')+')),ensure_ascii=False)')}
 if(commit)markLoaded(meta);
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
 else if(m.op==='autosave'){if(!initialized)throw Error('セーブ未読込');result=await autosave()}
 else {
 if(m.op==='reset'||m.op==='import'){savedCount=0;savedCompleted=0}
 if(!initialized&&!['reset','import'].includes(m.op))throw Error('セーブ未読込');
 if(m.op==='export'){result=py.runPython('service.dump()')}
 else {py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));result=JSON.parse(py.runPython('req=json.loads(request_json); json.dumps(service.browser_view(service.dispatch(req["op"],req["arg"])),ensure_ascii=False)'))}
 if(m.op==='reset'||m.op==='import')initialized=true;
 }
 self.postMessage({id:m.id,result});
 }catch(e){self.postMessage({id:m.id,error:String(e)});}}
