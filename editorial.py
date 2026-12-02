"""Deterministic, evidence-based fictional competitive journalism. No external API."""
from datetime import date,timedelta
from collections import Counter

LABELS={'victory_br':'Solo Victory Cup','victory_reload':'Solo Reload Victory Cup','victory_duo_reload':'Duos Reload Victory Cup','cash':'Solo Cash Cup','cash_duos':'Duos Cash Cup','cash_trios':'Trios Cash Cup','cash_squads':'Squads Cash Cup','major':'FNCS Major','reload':'FNCS Solo Reload','world':'Global Championship','practice':'Division 1 Practice','performance':'Performance Evaluation'}
LABELS.update({'division'+str(i):'Division '+str(i)+' Cup' for i in range(1,6)})
MAX_ARTICLES=240

def prepare(s):
 s.setdefault('editorial',[])
 return s

def day_date(w,d):return (date(2026,4,1)+timedelta(days=(w-1)*7+d)).isoformat()
def money(n):return f'${n:,}'
def label(ev):return ev['region']+' '+LABELS.get(ev['kind'],ev['kind'])
def names(ids,ps):return ' / '.join(ps[i]['name'] for i in ids)
def leaders(totals):
 top=max(totals.values(),default=0)
 return top,sorted(i for i,v in totals.items() if v==top) if top else []
def snapshot(ps):return {i:p['total'] for i,p in ps.items()}

def publish(s,w,d,ps,before,events,pending):
 """Use only today's completed events and already played pending rounds."""
 articles=[]
 def add(kind,title,body,players=(),event=None,stats=None):
  articles.append(dict(id=f'N{w:04}-{d}-{kind}-{sum(a["kind"]==kind for a in articles)}',week=w,date=day_date(w,d),kind=kind,title=title,body=body,players=list(dict.fromkeys(players)),event_id=event['id'] if event else None,stats=stats or {}))
 # Standings changes are measured at the end of each day, not imaginary intra-match transitions.
 after=snapshot(ps);old_top,old_ids=leaders(before);new_top,new_ids=leaders(after)
 if new_top and new_ids!=old_ids:
  new_only=[i for i in new_ids if i not in old_ids]
  if not old_ids or new_only or (len(old_ids)>1 and len(new_ids)==1):
   title=('初代賞金ランキング首位が決定' if not old_ids else '賞金王交代' if len(new_ids)==1 else '賞金ランキング首位タイが発生')+'：'+names(new_ids[:3],ps)
   suffix=f' ほか{len(new_ids)-3}人' if len(new_ids)>3 else ''
   runner=max((v for i,v in after.items() if i not in new_ids),default=0)
   old_text='前日終了時点では賞金獲得者なし。' if not old_ids else f'前日首位は{names(old_ids[:3],ps)}'+(f' ほか{len(old_ids)-3}人' if len(old_ids)>3 else '')+f'（{money(old_top)}）。'
   body=[old_text+f' 本日終了時点で{names(new_ids[:3],ps)}{suffix}が生涯賞金{money(new_top)}で'+('単独首位。' if len(new_ids)==1 else f'{len(new_ids)}人の同率首位。'),f'次の順位との差は{money(new_top-runner)}。給与を含めないゲーム内競技賞金の集計。']
   add('prize_king',title,body,new_ids[:3]+old_ids[:3],stats=dict(previous=old_top,current=new_top,leaders=new_ids,previous_leaders=old_ids,gap=new_top-runner))
 # Identify the first paid result in chronological recording order, then feature the largest first payout.
 first={};running=dict(before)
 for ev in events:
  for row in ev['results']:
   pay=row.get('prize_each',0)
   if pay<=0:continue
   for i in row['players']:
    if running.get(i,0)==0:first[i]=(pay,ev,row)
    running[i]=running.get(i,0)+pay
 if first:
  i,(pay,ev,row)=min(first.items(),key=lambda item:(-item[1][0],item[0]))
  p=ps[i];vr=row['vr'];kills=row['kills']
  add('rookie',p['name']+'、キャリア初賞金を獲得！',[f'{label(ev)}で最終順位{row["rank"]}位、個人賞金{money(pay)}を獲得。記録上これがゲーム内キャリア初の賞金となった。',f'主戦場は{p["home"]}。決勝で{kills}キル・{vr}VRを記録。本日は全体で{len(first)}人が初賞金を獲得した。実際の選手の年齢や競技歴とは無関係。'],[i],ev,dict(player=i,prior_total=before.get(i,0),first_prize=pay,rank=row['rank'],new_earners=len(first)))
 # A genuine upset: a paid final result from a relatively low qualifying rank.
 upset=[]
 for ev in events:
  if not ev['qualifier']:continue
  qr={tuple(x['players']):x['rank'] for x in ev['qualifier']}
  count=len(ev['results'])
  for row in ev['results']:
   rank=qr.get(tuple(row['players']))
   if rank is None or rank<max(10,count//2) or rank-row['rank']<10 or row['prize_each']<=0:continue
   if ev['kind'].startswith('victory') or ev['kind']=='performance':
    if not row['vr']:continue
   elif row['rank']>3:continue
   upset.append((rank-row['rank'],row['prize_each'],ev['id'],ev,row,rank))
 if upset:
  _,pay,_,ev,row,qrank=max(upset,key=lambda x:(x[0],x[1],x[2],tuple(x[4]['players'])))
  team=names(row['players'],ps)
  add('upset',f'番狂わせ！ {team}が予選{qrank}位から躍進',[f'{label(ev)}で予選{qrank}位から最終順位表{row["rank"]}位へ上昇。決勝で{row["kills"]}キル・{row["vr"]}VRを記録した。',f'個人賞金{money(pay)}、チーム合計{money(row["team_prize"])}。予選から{qrank-row["rank"]}順位上げた結果に注目した。'],row['players'],ev,dict(qualifier_rank=qrank,final_rank=row['rank'],prize_each=pay))
 # Preview a real pending round on its next scheduled day. Never access future results.
 choices=[]
 for ev in pending:
  if ev['last_offset']!=d:continue
  k=ev['kind'];rd=ev['rounds']
  if k=='major':
   key={2:'Play-In Day 1',3:'Play-In 累計',5:'決勝 Day 1'}.get(d)
   nxt={2:'Play-In Day 2',3:'Heats',5:'決勝 Day 2'}.get(d)
  elif k=='division1':
   key='Day 1' if d==3 else '予選 累計';nxt='予選 Day 2' if d==3 else '決勝'
  elif k.startswith('division'):
   key='Day 1';nxt='Day 2'
  elif k=='world':key='決勝 Day 1';nxt='決勝 Day 2'
  else:key='予選';nxt='決勝'
  if key and nxt and rd.get(key):
   priority=4 if k in ('major','world') else 3 if k.startswith('cash_') or k=='division1' else 2
   choices.append((priority,ev,key,nxt))
 if choices:
  # Rotate region deterministically rather than featuring the same region every day.
  order=('OCE','ASIA','ME','EU','BR','NAC','NAW','LAN')
  _,ev,key,nxt=sorted(choices,key=lambda x:(-x[0],(order.index(x[1]['region'])-w-d)%len(order),x[1]['id']))[0]
  rd=ev['rounds'][key];top=rd[0];second=rd[1] if len(rd)>1 else None
  lead=top['points']-(second['points'] if second else 0)
  team=names(top['players'],ps);tomorrow=day_date(w,d+1)
  detail=f'2位は{names(second["players"],ps)}（{second["points"]}pt）、差は{lead}pt。' if second else '現在の順位表は1組のみ。'
  add('preview',f'大会展望：{label(ev)}、{team}に注目',[f'{tomorrow}の{nxt}に向け、開催済みの{key}では{team}が{top["points"]}ptで首位。{detail}',f'次のラウンドでは順位が変わる可能性がある。現在判明している順位表に基づく展望で、未来の結果や賞金は未確定。'],top['players']+(second['players'] if second else []),ev,dict(round=key,next_round=nxt,next_date=tomorrow,points=top['points'],gap=lead))
 # A compact match report so result news still exists on days without an upset.
 paid=[ev for ev in events if ev['pool']>0 and ev['results']]
 if paid:
  ev=max(paid,key=lambda x:(x['pool'],x['id']));row=ev['results'][0];team=names(row['players'],ps)
  add('result_report',f'{label(ev)}：{team}が最終順位表首位',[f'{row["points"]}pt・{row["kills"]}キル・{row["vr"]}VR。個人賞金{money(row["prize_each"])}を記録した。',f'参加{len(ev["entrants"])}組（ソロは人数）、決勝{len(ev["results"])}組。大会賞金総額は{money(ev["pool"])}。'],row['players'],ev,dict(rank=row['rank'],prize_each=row['prize_each'],pool=ev['pool']))
 s['editorial'].extend(articles)
 if len(s['editorial'])>MAX_ARTICLES:del s['editorial'][:-MAX_ARTICLES]
 return articles
