"""Local, bounded, deterministic decision policies for fictional game careers."""
import random, statistics
from collections import Counter
from datetime import date,timedelta
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
SKILLS=('fighting','rotation','endgame','consistency','adaptability')
GOALS=('first_prize','division_climb','world_title','overseas','consistent','major_title')
STYLES=('aggressive','strategist','balanced','traveler','patient')
def clamp(x,a,b):return max(a,min(b,x))
def prepare(s):
 s.setdefault('autonomy_start_week',s['week']+1)
 for p in s['players']:
  c=p['career']
  if 'autonomy' in c:continue
  rng=random.Random(str(s['seed'])+':agent:'+p['id'])
  style=rng.choice(STYLES)
  c['autonomy']={'style':style,'risk':round(rng.uniform(.2,.95),3),'energy':100.,'goal':'first_prize' if not p['total'] else 'consistent','focus':min(SKILLS,key=lambda k:p['abilities'][k]),'reason':'初期方針','regions':{},'history':[],'days':0,'actions':{},'goal_since':s['week'],'goal_baseline':p['total'],'goal_progress':0,'offers_rejected':0}
 return s
def plan(s,w,ps):
 locked={i for t in s['world_slots'] for i in t}
 for p in ps.values():
  c=p['career'];a=c['autonomy'];old=a['goal']
  if p['id'] in locked:goal='world_title';reason='世界大会出場権を獲得'
  elif not p['total']:goal='first_prize';reason='キャリア初賞金を目指す'
  elif a['style']=='traveler' or (a['risk']>.74 and p['overseas']>p['total']*.18):goal='overseas';reason='海外遠征への志向・獲得実績'
  elif p.get('division',3)>1:goal='division_climb';reason='主戦場のDivision昇格を優先'
  elif c['ambition']>.75 and c['recent_performance']>.55:goal='major_title';reason='直近の好成績からFNCS上位を目指す'
  else:goal='consistent';reason='安定した成績と賞金獲得を目指す'
  if goal!=old:a.update(goal=goal,goal_since=w,goal_baseline=p['total'],goal_progress=0)
  a['reason']=reason
  bonus={'aggressive':'fighting','strategist':'rotation','traveler':'adaptability','patient':'consistency'}.get(a['style'])
  goal_skill={'overseas':'adaptability','world_title':'endgame','consistent':'consistency','division_climb':'rotation','major_title':'endgame'}.get(goal)
  a['focus']=min(SKILLS,key=lambda k:p['abilities'][k]-(5 if k==bonus else 0)-(5 if k==goal_skill else 0))
def travel_probability(p,dest,minimum=0):
 c=p['career'];a=c.get('autonomy')
 base=max(minimum,p['travel_tendency'])
 if not a:return clamp(base,0,1)
 mem=a['regions'].get(dest,{})
 # Bounded exploration: prior results and prize success can favor regions, but no hard region cap.
 evidence=mem.get('score',.5)-.5
 factor=(1.25 if a['goal']=='overseas' else 1.0)*(1.15 if a['style']=='traveler' else 1)
 factor*=1+evidence*.9+min(.25,mem.get('paid',0)*.025)
 factor*=.7+.6*a['risk']
 factor*=.55+.45*a['energy']/100
 return clamp(max(minimum*.6,base*factor),0,1)
def partner_bonus(p,q):
 a=p['career']['autonomy'];b=q['career']['autonomy']
 return (4 if a['goal']==b['goal'] else 0)+ (3 if a['style']!=b['style'] else 0)-4*abs(a['risk']-b['risk'])
def split_factor(p,q,chem):
 a=p['career']['autonomy'];b=q['career']['autonomy']
 return clamp(1+.25*(a['risk']+b['risk']-1)+(.2 if a['goal']!=b['goal'] else -.15)-(.15 if chem>85 else 0),.6,1.5)
def accepts(p,pay,members):
 c=p['career'];a=c['autonomy']
 # Simulated preference for contract pay, team stability and a familiar teammate.
 floor=250+250*c['ambition']+200*a['risk']
 if a['goal']=='world_title':floor+=100
 if p['duo_id'] and any(q['id']==p['duo_id'] for q in members):floor-=200
 yes=pay>=floor
 if not yes:a['offers_rejected']+=1
 return yes
def daily(s,w,d,ps,events,pending):
 workload=Counter();paid=Counter();observed=Counter()
 for ev in events:
  r=ev['region']
  for team in ev['entrants']:
   for i in team:workload[i]+=1
  qr={tuple(x['players']):x['rank'] for x in ev['qualifier']}
  finals={tuple(x['players']):x for x in ev['results']}
  for team in ev['entrants']:
   t=tuple(team);row=finals.get(t)
   score=.55+.45*(1-(row['rank']-1)/max(1,len(finals)-1)) if row else .55*(1-(qr.get(t,len(qr))-1)/max(1,len(qr)-1)) if qr else .1
   prize=row.get('prize_each',0) if row else 0
   for i in team:
    paid[i]+=prize;observed[i]+=1
    if r not in REGIONS:continue
    a=ps[i]['career']['autonomy'];m=a['regions'].setdefault(r,{'entries':0,'paid':0,'prize':0,'score':.5})
    m['entries']+=1;m['paid']+=int(prize>0);m['prize']+=prize;m['score']=round(.8*m['score']+.2*score,4)
 for ev in pending:
  if ev['last_offset']==d:
   for team in ev['entrants']:
    for i in team:workload[i]+=1
 today=(date(2026,4,1)+timedelta(days=(w-1)*7+d)).isoformat()
 for i,p in ps.items():
  c=p['career'];a=c['autonomy'];before=a['energy'];load=workload[i];focus=a['focus'];gain=0
  if load:
   action='competition';reason=f'本日{load}大会・ラウンドに参加';energy=before-5*load+3
  elif before<65 or c['fatigue']>65:
   action='rest';reason='疲労回復を優先';energy=before+22
  else:
   action='training';reason='目標に合わせた重点練習';energy=before-4
   gain=round(.025+.055*c['work_ethic']*(before/100),3)
   old=p['abilities'][focus];p['abilities'][focus]=round(min(99,old+gain),2);gain=round(p['abilities'][focus]-old,2)
  a['energy']=round(clamp(energy,0,100),2);a['days']+=1
  a['actions'][action]=a['actions'].get(action,0)+1
  a['goal_progress']=p['total']-a['goal_baseline']
  a['history'].append({'date':today,'action':action,'reason':reason,'focus':focus if action=='training' else None,'gain':gain,'energy':a['energy'],'entries':load,'prize':paid[i]})
  if len(a['history'])>14:del a['history'][:-14]
  c['rating_history'][-1]=round(sum(p['abilities'][k]*v for k,v in zip(SKILLS,(.29,.27,.23,.15,.06))),3)
def validate(s):
 for p in s['players']:
  a=p['career'].get('autonomy')
  if not a:continue
  assert a['goal'] in GOALS and a['style'] in STYLES and a['focus'] in SKILLS
  assert 0<=a['energy']<=100 and 0<=a['risk']<=1 and len(a['history'])<=14
  assert a['days']==sum(a['actions'].values())
  assert all(m['entries']>=m['paid']>=0 and 0<=m['score']<=1 and m['prize']>=0 for m in a['regions'].values())
 return True
