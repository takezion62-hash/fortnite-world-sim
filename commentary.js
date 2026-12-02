/* Match commentary from revealed SIM frames only. */
(function(root){
const key=x=>x.players.join('\u0001'),labels={A:'対面・キル狙い',P:'順位重視',B:'バランス',V:'ビクロイ狙い'};
function generate(src,step,rows,previous,playerName){
 const team=x=>x.players.map(playerName).join(' / '),out=[],say=(speaker,text)=>out.push({speaker,text});
 if(!step){say('実況',src.region+'の大会、観戦スタート！');say('解説',src.knockout?'ビクロイ突破のあるラウンドです。':'キル・順位・ポイントの積み重ねに注目しましょう。');return out}
 const last=rows.filter(x=>x.last);if(!last.length)return out;
 const wins=last.filter(x=>x.last[2]===1).sort((a,b)=>b.last[3]-a.last[3]||a.last[1]-b.last[1]),winner=wins[0];
 const lead=rows[0],runner=rows[1],gap=runner?lead.points-runner.points:null,prev=previous||[],oldLead=prev[0],byId=new Map(prev.map(x=>[key(x),x]));
 const killers=last.slice().sort((a,b)=>b.last[3]-a.last[3]||a.rank-b.rank),killer=killers[0],ties=killers.filter(x=>x.last[3]===killer.last[3]).length;
 if(winner){say('実況','第'+(src.first_match+step-1)+'試合終了！ '+team(winner)+'がロビー'+winner.last[1]+'で'+winner.last[3]+'キル・ビクロイ！'+(wins.length>1?' 全体では'+wins.length+'組が勝利しました！':''));if(src.knockout)say('解説',team(winner)+'はVR突破。次の試合には勝利済みチームは出場しません。')}
 say('実況','今回の最多キルは'+team(killer)+'の'+killer.last[3]+'K'+(ties>1?'（同率'+ties+'組）':'')+'！');
 if(step>1&&oldLead&&key(oldLead)!==key(lead))say('実況','首位交代！ '+team(oldLead)+'から'+team(lead)+'に変わりました。累計'+lead.points+'pt！');
 else say('実況',team(lead)+'が累計'+lead.points+'ptで首位。'+(gap===null?'':gap===0?'2位と同ポイント、タイブレークで上回っています。':'2位との差は'+gap+'ptです。'));
 const moves=last.map(x=>({x,old:byId.get(key(x))})).filter(m=>m.old).map(m=>({...m,delta:m.old.rank-m.x.rank})).sort((a,b)=>b.delta-a.delta||a.x.rank-b.x.rank);
 if(moves.length&&moves[0].delta>=3){const m=moves[0];say('実況','大ジャンプ！ '+team(m.x)+'が'+m.old.rank+'位から'+m.x.rank+'位へ、'+m.delta+'順位アップ！')}
 const drop=moves.slice().sort((a,b)=>a.delta-b.delta)[0];if(drop&&drop.delta<=-5&&drop.x.rank<=50)say('解説',team(drop.x)+'は'+drop.old.rank+'位から'+drop.x.rank+'位に後退。今回は'+drop.x.last[2]+'位でした。');
 const sw=last.map(x=>({x,old:byId.get(key(x))})).find(m=>m.old?.last?.[5]&&m.x.last[5]&&m.old.last[5]!==m.x.last[5]&&m.x.rank<=10);
 if(sw)say('解説',team(sw.x)+'は前試合の「'+labels[sw.old.last[5]]+'」から「'+labels[sw.x.last[5]]+'」に変更。今回'+sw.x.last[2]+'位・'+sw.x.last[3]+'Kです。');
 else if(lead.last&&labels[lead.last[5]])say('解説','首位の'+team(lead)+'は「'+labels[lead.last[5]]+'」を選択し、'+lead.last[2]+'位・'+lead.last[3]+'K。');
 const remain=src.matches-step;
 if(!remain)say('実況','全試合の再生終了！ '+team(lead)+'がこの順位表の首位、'+lead.points+'ptでフィニッシュ！');
 else if(gap!==null&&gap<=5)say('解説','首位争いは僅差。残り'+remain+'試合、順位が動く可能性があります。');
 else say('解説','残り'+remain+'試合。'+(remain===1?'最後の順位変動に注目です！':'累計ポイントの変化に注目しましょう。'));
 return out;
}
if(typeof module!=='undefined'&&module.exports)module.exports={generate};else root.FWSCommentary={generate};
})(globalThis);
