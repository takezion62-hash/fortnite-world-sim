let py;
async function init(){
 importScripts('https://cdn.jsdelivr.net/pyodide/v0.27.7/full/pyodide.js');
 py=await loadPyodide({indexURL:'https://cdn.jsdelivr.net/pyodide/v0.27.7/full/'});
 for(const f of ['ai.py','division_v12.py','engine.py','daily_engine.py','service.py','initial.json','roster_expansion_07.json']){const resp=await fetch(new URL(f,self.location.href),{cache:'no-cache'});if(!resp.ok)throw Error('Missing '+f);py.FS.writeFile(f,await resp.text());}
 py.runPython('import sys; sys.path.insert(0,"."); import service,json; service.initial()');
}
self.onmessage=async({data:m})=>{try{if(!py)await init();py.globals.set('request_json',JSON.stringify({op:m.op,arg:m.arg??null}));const output=py.runPython('req=json.loads(request_json); json.dumps(service.dispatch(req["op"],req["arg"]),ensure_ascii=False)');self.postMessage({id:m.id,result:JSON.parse(output)});}catch(e){self.postMessage({id:m.id,error:String(e)});}};
