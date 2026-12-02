/* Read-only next-match tactics: disclose only the strategy code, never the next result. */
(function(root){
 const marks={A:{icon:'⚔️',label:'対面・キル狙い',short:'キル'},P:{icon:'🛡️',label:'順位重視',short:'順位'},B:{icon:'⚖️',label:'バランス',short:'両立'},V:{icon:'👑',label:'ビクロイ狙い',short:'VR'},Q:{icon:'✅',label:'VR突破済み',short:'突破'},E:{icon:'🏁',label:'ラウンド終了',short:'終了'},U:{icon:'❔',label:'戦術記録なし',short:'不明'}};
 const valid=c=>['A','P','B','V'].includes(c);
 function nextPlan(row,step,total,knockout){
  if(knockout&&row.matches.some(m=>m[0]<=step&&m[2]===1))return {code:'Q',changed:false};
  if(step>=total)return {code:'E',changed:false};
  const next=row.matches.find(m=>m[0]===step+1),prior=row.matches.find(m=>m[0]===step);
  const code=valid(next?.[5])?next[5]:'U';
  return {code,changed:valid(code)&&valid(prior?.[5])&&prior[5]!==code};
 }
 const api={marks,nextPlan};
 if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.FWSNextPlan=api;
})(globalThis);
