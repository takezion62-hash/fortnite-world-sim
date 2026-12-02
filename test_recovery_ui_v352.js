const fs=require('fs'),assert=require('assert'),vm=require('vm');
const html=fs.readFileSync('index.html','utf8'),script=html.match(/<script>([\s\S]*?)<\/script>/)[1];
new vm.Script(script);
const start=script.indexOf('let recoveryBackup=false'),end=script.indexOf('(async()=>{disable(true);',start);
const nodes=Object.fromEntries(['backupButton','previewButton','repairButton','recoveryInfo'].map(x=>[x,{}]));
let release;const ctx={$:id=>nodes[id],call:()=>new Promise(res=>{release=res}),fmt:String};
vm.createContext(ctx);vm.runInContext(script.slice(start,end),ctx);
(async()=>{const run=ctx.recoveryPreview();assert(nodes.recoveryInfo.textContent.includes('開始'));assert(nodes.backupButton.disabled);release({week:1,event_count:7,report:{changed_players:1,old_total:100,new_total:50,old_appearances:5,new_appearances:4,fields:{total:1}}});await run;assert(nodes.recoveryInfo.textContent.includes('100 → 50'));assert(!nodes.backupButton.disabled);assert(nodes.repairButton.disabled);console.log('RECOVERY UI PROGRESS PASS')})().catch(e=>{console.error(e);process.exitCode=1});
