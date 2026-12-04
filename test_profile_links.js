const fs=require('fs'),assert=require('assert'),vm=require('vm');
const h=fs.readFileSync('index.html','utf8');
const script=h.match(/<script>([\s\S]*?)<\/script>/)[1];
new vm.Script(script);
const start=script.indexOf('function playerLinks('),end=script.indexOf('let liveRegion=',start);
assert(start>=0&&end>start);
const name=id=>({'A':'同名 <A>','B':'同名 <A>','C':'C','D':'D'}[id]||id);
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let paused=0,stopped=0,requested=[],close;
const elements={eventProfileModal:{open:false,scrollTop:90,showModal(){this.open=true},addEventListener(k,fn){close=fn}},eventProfileDetail:{innerHTML:'',querySelectorAll(){return []}},detail:{innerHTML:'unchanged tournament ranking'},modal:{open:true,showModal(){throw Error('should not reopen')}}};
const $=id=>elements[id];
const call=async(op,arg)=>{requested.push([op,arg]);return {name:name(arg.id),home:'ASIA',role:'IGL',weekly:[],career:{fatigue:0,morale:70,rating_history:[],autonomy:null},abilities:{},by_event:{},history:[]}};
const sandbox={$,name,esc,call,fmt:String,org:()=>'',chart:()=>'',agentCard:()=>'',tacticBars:()=>'',bars:()=>'',replayPause:()=>paused++,stopReplay:()=>stopped++,status:()=>{},kinds:{}};
vm.createContext(sandbox);vm.runInContext(script.slice(start,end),sandbox);
(async()=>{
 for(let n=1;n<=4;n++){const links=sandbox.playerLinks(['A','B','C','D'].slice(0,n));assert.equal((links.match(/class="player-link"/g)||[]).length,n);assert(links.includes('同名 &lt;A&gt;'));assert(links.includes('data-id="A"'));if(n>1)assert(links.includes('data-id="B"'))}
 await sandbox.openEventPlayer('B');
 assert.equal(JSON.stringify(requested),JSON.stringify([['profile_section',{id:'B',section:'base',cursor:null}]]));assert(elements.eventProfileDetail.innerHTML.includes('data-profile-part="history"'));assert.equal(paused,1);assert.equal(stopped,0);
 assert(elements.eventProfileDetail.innerHTML.includes('同名 &lt;A&gt;'));assert.equal(elements.detail.innerHTML,'unchanged tournament ranking');
 elements.eventProfileModal.open=false;close();assert.equal(elements.eventProfileDetail.innerHTML,'');await sandbox.openEventPlayer('B');assert.equal(requested.length,1);sandbox.invalidateProfiles();await sandbox.openEventPlayer('B');assert.equal(requested.length,2);
 assert(script.includes('playerLinks(r.players,lookup)'));
 assert(script.includes('playerLinks(x.players)'));
 console.log('PROFILE LINKS PASS: solo/duo/trio/squad, escaped names, stable IDs, preserved ranking/replay');
})().catch(e=>{console.error(e);process.exitCode=1});
