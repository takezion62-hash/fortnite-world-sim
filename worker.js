let py, initPromise, savedCount=0, savedCompleted=0, initialized=false;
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
 // Previous last week may have gained events, while older weeks are immutable.
 for(let i=Math.max(0,Math.min(savedCount,savedCompleted));i<n;i++)chunks.push([i,py.runPython('service.save_week('+i+')')]);
 const d=await db();
 await new Promise((resolve,reject)=>{const t=d.transaction('saves','readwrite'),st=t.objectStore('saves');
 for(const [i,blob] of chunks)st.put(blob,'v19-week-'+i);
 for(let i=n;i<savedCount;i++)st.delete('v19-week-'+i);
 st.put({version:19,count:n,core},'current_v19');
 t.oncomplete=()=>{d.close();resolve()};t.onerror=t.onabort=()=>{d.close();reject(t.error||Error('保存失敗'))}});
 savedCount=n;savedCompleted=completed;return true
}
async function restore(){
 const meta=await read('current_v19');
 if(meta){
  if(meta.version!==19||!Number.isInteger(meta.count)||meta.count<0)throw Error('セーブ情報が不正です');
  input(meta.core);py.runPython('service.restore_begin(save_blob)');
  const connection=await db();
  try{for(let i=0;i<meta.count;i++){const blob=await read('v19-week-'+i,connection);if(typeof blob!=='string')throw Error('週データ不足 W'+(i+1));input(blob);py.runPython('service.restore_week(save_blob)')}}finally{connection.close()}
  const result=py.runPython('json.dumps(service.browser_view(service.restore_finish()),ensure_ascii=False)');savedCount=meta.count;savedCompleted=py.runPython("service.state['week']-int(bool(service.state.get('day_offset',0)))");initialized=true;return JSON.parse(result)
 }
 const legacy=await read('current');if(legacy){input(legacy);const result=py.runPython('json.dumps(service.browser_view(service.load(save_blob)),ensure_ascii=False)');savedCount=0;initialized=true;return JSON.parse(result)}
 const result=py.runPython('json.dumps(service.browser_view(service.initial()),ensure_ascii=False)');initialized=true;return JSON.parse(result)
}
self.onmessage=async({data:m})=>{try{
 if(!initPromise)initPromise=init();await initPromise;
 let result;
 if(m.op==='restore')result=await restore();
 else if(m.op==='autosave'){if(!initialized)throw Error('セーブ未読込');result=await autosave()}
 else {
 if(m.op==='reset'||m.op==='import'){savedCount=0;savedCompleted=0}
 if(!initialized&&!['reset','import'].includes(m.op))throw Error('セーブ未読込');
 if(m.op==='export'){result=py.runPython('service.dump()')}
 else {py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));result=JSON.parse(py.runPython('req=json.loads(request_json); json.dumps(service.browser_view(service.dispatch(req["op"],req["arg"])),ensure_ascii=False)'))}
 if(m.op==='reset'||m.op==='import')initialized=true;
 }
 self.postMessage({id:m.id,result});
 }catch(e){self.postMessage({id:m.id,error:String(e)});}};
