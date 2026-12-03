"""Persistent independent format rosters. All memberships, roles and results are fictional."""
import random, statistics
import career_mode
from collections import defaultdict, Counter
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
# FNCS/Division/Practice/World continue using the original duo_id and qualification slots.
SLOTS={'br_duo':2,'reload_duo':2,'reload_elite':2,'zb_duo':2,'zb_reload_duo':2,'br_trio':3,'br_squad':4,'console_duo':2,'unreal_duo':2}
EVENT_SLOT={'cash_duos':'br_duo','victory_duo_br':'br_duo','championship_cup':'br_duo','victory_duo_reload':'reload_duo','reload_elite':'reload_elite','reload_world':'reload_elite','zb_duo_cash':'zb_duo','zb_reload_duo_cash':'zb_reload_duo','cash_trios':'br_trio','performance':'br_trio','cash_squads':'br_squad','victory_squad_br':'br_squad','console_cash':'console_duo','unreal_cup':'unreal_duo'}
LABELS={'br_duo':'BR デュオ','reload_duo':'Reload デュオ','reload_elite':'Reload Elite','zb_duo':'Zero Build デュオ','zb_reload_duo':'Zero Build Reload','br_trio':'BR トリオ','br_squad':'BR スクワッド','console_duo':'Console デュオ','unreal_duo':'Unreal デュオ'}
def active(s,w):return w>=s.get('format_teams_start_week',10**12)
def prepare(s):
 s.setdefault('format_teams_start_week',s['week']+1)
 s.setdefault('format_teams',{})
 s.setdefault('format_team_changes',[])
 s['rules']['format_teams_v37']={'first_week':s['format_teams_start_week'],'slots':SLOTS,'events':EVENT_SLOT,'scope':'same home region; independent persistent teams; qualification rosters frozen; next-week migration; simulated roles and chemistry'}
def eligible(p,slot,w):
 if p.get('joined_week',1)>w:return False
 profile=p['career'].get('sim_platform',{})
 if slot=='console_duo':return profile.get('primary')=='Console' and profile.get('rank')!='Gold'
 if slot=='unreal_duo':return profile.get('rank')=='Unreal'
 return True
def skill(p,slot):
 a=p['abilities']
 if slot.startswith('zb'):return .36*a['fighting']+.30*a['rotation']+.14*a['endgame']+.10*a['consistency']+.10*a['adaptability']
 if 'reload' in slot:return .37*a['fighting']+.17*a['rotation']+.20*a['endgame']+.15*a['consistency']+.11*a['adaptability']
 return .29*a['fighting']+.27*a['rotation']+.23*a['endgame']+.15*a['consistency']+.06*a['adaptability']
def roles(members,ps):
 remaining=list(members);out={}
 for label,key in zip(('IGL','Fragger','Refresher','Support'),('rotation','fighting','adaptability','consistency')):
  if not remaining:break
  best=max(remaining,key=lambda i:(ps[i]['abilities'][key],i))
  out[best]=label;remaining.remove(best)
 return out
def observe(s):
 scores=defaultdict(lambda:defaultdict(list))
 if not s['weeks']:return scores
 # One pass over last week's actual entries, not over career history.
 for ev in s['weeks'][-1]['events']:
  slot=EVENT_SLOT.get(ev['kind'])
  if not slot:continue
  finals={tuple(sorted(x['players'])):x['rank'] for x in ev['results']}
  quals={tuple(sorted(x['players'])):x['rank'] for x in ev['qualifier']}
  for members in ev['entrants']:
   t=tuple(sorted(members))
   score=.55+.45*(1-(finals[t]-1)/max(1,len(finals)-1)) if t in finals else .55*(1-(quals.get(t,len(quals))-1)/max(1,len(quals)-1)) if quals else .1
   scores[slot][t].append(score)
 return scores
def update(s,w,ps):
 if not active(s,w):return
 observed=observe(s);changes=[]
 qualified={tuple(sorted(t)) for t in s.get('elite_slots',[])}
 locked={i for t in qualified for i in t}
 for idx,(slot,size) in enumerate(SLOTS.items()):
  rng=random.Random(s['seed']+3700019*w+100003*idx)
  old=s['format_teams'].get(slot,[]);used=set();keep=[]
  # Format-specific results, chemistry and loyalty govern retention after four weeks.
  for rec in old:
   members,chem,since,score,entries=rec;t=tuple(members)
   if not all(eligible(ps[i],slot,w) for i in t):continue
   if slot=='reload_elite' and any(i in locked for i in t) and t not in qualified:continue
   seen=observed[slot].get(t,[])
   if seen:
    avg=statistics.mean(seen);score=round(.75*score+.25*avg,4);entries+=len(seen)
    chem=round(max(35,min(99,.85*chem+.15*(62+33*avg))),2)
   loyalty=statistics.mean(ps[i]['career']['loyalty'] for i in t)
   split=entries>0 and w-since>=4 and rng.random()<min(.30,.025+max(0,.55-score)*.4+max(0,75-chem)*.003)*(1-.55*loyalty)
   if split and not (slot=='reload_elite' and t in qualified):
    changes.append({'week':w,'slot':slot,'action':'split','members':members});continue
   keep.append([members,chem,since,score,entries]);used.update(t)
  # Legacy Elite qualifiers remain a frozen team even when format rosters are introduced midseason.
  if slot=='reload_elite':
   for t in sorted(qualified):
    if not any(i in used for i in t):
     keep.append([list(t),75.,w,.5,0]);used.update(t)
  byhome=defaultdict(list)
  ratings={}
  for p in ps.values():
   i=p['id']
   if i in used or not eligible(p,slot,w):continue
   if slot=='reload_elite' and i in locked:continue
   ratings[i]=skill(p,slot);byhome[p['home']].append(i)
  for region in REGIONS:
   pool=byhome[region]
   # Bounded matching window: avoid quadratic searches through the 14,000-player roster.
   pool.sort(key=lambda i:ratings[i]+rng.uniform(-12,12))
   if career_mode.PLAYER_ID in pool:pool.remove(career_mode.PLAYER_ID);pool.append(career_mode.PLAYER_ID)
   while len(pool)>=size:
    lead=pool.pop();members=[lead]
    while len(members)<size:
     start=max(0,len(pool)-16)
     candidates=range(start,len(pool))
     if lead==career_mode.PLAYER_ID:
      candidates=sorted(range(len(pool)),key=lambda j:(abs(ratings[lead]-ratings[pool[j]]),pool[j]))[:16]
     chosen=max(candidates,key=lambda j:-abs(ratings[lead]-ratings[pool[j]])*.65+(4 if ps[pool[j]]['career']['role'] not in {ps[i]['career']['role'] for i in members} else 0)-(18 if any(ps[i].get('duo_id')==pool[j] for i in members) else 0)+rng.uniform(-8,8))
     members.append(pool.pop(chosen))
    members.sort();spread=max(ratings[i] for i in members)-min(ratings[i] for i in members)
    chem=round(max(45,min(98,83-.45*spread+3*(len({ps[i]['career']['role'] for i in members})>1)+rng.gauss(0,4))),2)
    keep.append([members,chem,w,.5,0])
    if old:changes.append({'week':w,'slot':slot,'action':'join','members':members})
  keep.sort(key=lambda rec:rec[0])
  s['format_teams'][slot]=keep
 # Bound the extra news history, avoid huge first-week announcements.
 s['format_team_changes']=(s['format_team_changes']+changes)[-100:]
def context(s,ps,w):
 rosters={};chemistry={}
 if active(s,w):
  for slot,records in s['format_teams'].items():
   byhome={r:[] for r in REGIONS};chem={}
   for members,value,*_ in records:
    t=tuple(members);byhome[ps[t[0]]['home']].append(t);chem[t]=value
   rosters[slot]=byhome;chemistry[slot]=chem
 return rosters,chemistry
def validate(s):
 if 'format_teams' not in s:return True # old save prior to migration
 assert set(s['format_teams'])<=set(SLOTS)
 assert len(s.get('format_team_changes',[]))<=100
 ps={p['id']:p for p in s['players']}
 if active(s,s['week']):assert set(s['format_teams'])==set(SLOTS)
 for slot,records in s['format_teams'].items():
  used=set()
  for members,chem,since,score,entries in records:
   assert len(members)==SLOTS[slot] and members==sorted(set(members))
   assert all(i in ps and i not in used for i in members)
   assert len({ps[i]['home'] for i in members})==1
   assert 35<=chem<=99 and 1<=since<=s['week'] and 0<=score<=1 and isinstance(entries,int) and entries>=0
   used.update(members)
 return True
def detail(s,p):
 ps={q['id']:q for q in s['players']};out=[]
 for slot in SLOTS:
  for members,chem,since,score,entries in s.get('format_teams',{}).get(slot,[]):
   if p['id'] in members:
    rolemap=roles(members,ps)
    out.append({'slot':slot,'label':LABELS[slot],'members':[{'id':i,'name':ps[i]['name'],'role':rolemap[i]} for i in members],'chemistry':chem,'since':since,'score':score,'entries':entries})
    break
 return out
