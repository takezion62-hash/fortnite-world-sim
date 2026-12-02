/* Standings analysis of revealed scores only; no prediction of future match outcomes. */
(function(root){
 function analyze(rules,rows,step,total){
  const remain=Math.max(0,total-step),ended=remain===0,mode=rules.mode||'points',has=step>0;
  const leader=has?rows[0]||null:null,runner=has?rows[1]||null:null;
  const eligible=mode==='heat'?rows.filter(x=>!x.vr):rows;
  const cutoff=rules.cutoff==null?null:Math.min(rules.cutoff,eligible.length);
  const border=has&&cutoff?eligible[cutoff-1]:null;
  const next=has&&cutoff?eligible[cutoff]||null:null;
  const rankBy=new Map(eligible.map((x,i)=>[x.players.join('\u0001'),i+1]));
  const items=rows.map(x=>{
   const key=x.players.join('\u0001'),rank=rankBy.get(key)||0;
   const prize=mode==='vr'?x.vr*rules.vr_prize:(has?(rules.prizes||[])[x.rank-1]||0:0);
   let status='',needed=null,leadNeeded=null;
   if(mode==='vr')status=x.vr?'VR賞金獲得':'VR未獲得';
   else if((mode==='heat'||mode==='knockout')&&x.vr)status='VR突破';
   else if(mode==='knockout')status=ended?'突破なし':'1VR必要';
   else if(cutoff&&has){status=rank<=cutoff?(ended?'圏内終了':'暫定圏内'):(ended?'圏外終了':'暫定圏外');if(border&&rank>cutoff&&!ended)needed=Math.max(0,border.points-x.points+1)}
   if(has&&!ended&&leader&&x.rank>1&&mode==='points')leadNeeded=Math.max(0,leader.points-x.points+1);
   return {key,rank,prize,status,needed,leadNeeded}
  });
  return {remain,ended,leader,runner,gap:runner&&leader?leader.points-runner.points:null,border,next,cutoff,items,mode}
 }
 // Strictly exceed the reference score. An equal total may win on tie-breakers.
 function requiredPoints(teamPoints,referencePoints,referenceGain){return Math.max(0,referencePoints+Math.max(0,referenceGain)-teamPoints+1)}
 const api={analyze,requiredPoints};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.FWSRace=api
})(globalThis);
