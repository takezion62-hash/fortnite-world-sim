const fs=require('fs'),vm=require('vm'),assert=require('assert');
const source=fs.readFileSync('worker.js','utf8'),fetched=[],written=[],codes=[],messages=[];
let failInitial=false,failRestore=false,loaded=0;
const ctx={URL,Uint8Array,JSON,Promise,console,Error,self:{location:{href:'https://example.test/worker.js'},postMessage:m=>messages.push(m)},importScripts(){},fetch:async url=>{let f=url.pathname.split('/').pop();fetched.push(f);return {ok:!(f==='initial.json'&&failInitial),arrayBuffer:async()=>new Uint8Array([123,125]).buffer}},loadPyodide:async()=>({FS:{writeFile:(f,bytes)=>{assert(bytes instanceof Uint8Array);written.push(f)}},globals:{set:(k,v)=>{ctx[k]=v},delete:k=>{if(!Object.prototype.hasOwnProperty.call(ctx,k))throw Error("KeyError: '"+k+"'");delete ctx[k]}},runPython:code=>{codes.push(code);if(code.includes('progress=restore_progress')){if(code.includes('restore_finish'))assert(!('save_blob' in ctx));else assert.equal(ctx.save_blob,'legacy-json');ctx.restore_progress('audit W100 / 100');if(failRestore)throw Error('audit failure')}return code.includes('json.dumps')?'{"paged":true}':undefined}})};
vm.createContext(ctx);vm.runInContext(source,ctx);
(async()=>{
 await vm.runInContext('init()',ctx);
 assert(fetched.includes('roster_expansion_07.json')&&!fetched.includes('initial.json'));
 ctx.onLoaded=()=>loaded++;
 vm.runInContext("readSnapshot=async()=>({meta:{version:20},manifest:null,head:null,legacy:null});markLoaded=()=>{onLoaded()}",ctx);
 const progress=[];ctx.progress=v=>progress.push(v);await vm.runInContext('restore(progress)',ctx);assert(!fetched.includes('initial.json'));assert(progress.includes('audit W100 / 100'));assert(!('restore_progress' in ctx));assert(!('save_blob' in ctx));assert.equal(loaded,1);
 // Python dict deletion raises KeyError for missing keys, unlike JS delete.
 // Exercise V20, V19 and monolithic legacy success and real audit errors.
 for(const version of [20,19]){
  vm.runInContext("readSnapshot=async()=>({meta:{version:"+version+"},manifest:null,head:null,legacy:null})",ctx);
  await vm.runInContext('restore(progress)',ctx);assert(!('save_blob' in ctx));assert(!('restore_progress' in ctx));
  failRestore=true;const before=loaded;await assert.rejects(vm.runInContext('restore(progress)',ctx),/audit failure/);assert.equal(loaded,before);assert(!('restore_progress' in ctx));failRestore=false;
 }
 vm.runInContext("readSnapshot=async()=>({meta:null,manifest:null,head:null,legacy:'legacy-json'})",ctx);
 await vm.runInContext('restore(progress)',ctx);assert(!('save_blob' in ctx));assert(!('restore_progress' in ctx));
 failRestore=true;const before=loaded;await assert.rejects(vm.runInContext('restore(progress)',ctx),/audit failure/);assert.equal(loaded,before);assert(!('save_blob' in ctx));assert(!('restore_progress' in ctx));failRestore=false;
 vm.runInContext("readSnapshot=async()=>({meta:null,manifest:null,head:null,legacy:null})",ctx);
 failInitial=true;await assert.rejects(vm.runInContext('restore(()=>{})',ctx),/Missing initial.json/);
 failInitial=false;await vm.runInContext('restore(()=>{})',ctx);await vm.runInContext('restore(()=>{})',ctx);
 assert.equal(fetched.filter(f=>f==='initial.json').length,2);
 assert.equal(written.filter(f=>f==='initial.json').length,1);
 console.log('LAZY INITIAL ASSET, EXISTING RESTORE, FAILED FETCH RETRY AND BINARY FILE LOAD PASS')
})().catch(e=>{console.error(e);process.exitCode=1});
