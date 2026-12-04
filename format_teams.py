"""Persistent independent format rosters. All memberships, roles and results are fictional."""
import random, statistics, zlib
import career_mode
from collections import defaultdict, Counter
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
# FNCS/Division/Practice/World continue using the original duo_id and qualification slots.
SLOTS={'br_duo':2,'reload_duo':2,'reload_elite':2,'zb_duo':2,'zb_reload_duo':2,'br_trio':3,'br_squad':4,'console_duo':2,'unreal_duo':2}
EVENT_SLOT={'cash_duos':'br_duo','victory_duo_br':'br_duo','championship_cup':'br_duo','victory_duo_reload':'reload_duo','reload_elite':'reload_elite','reload_world':'reload_elite','zb_duo_cash':'zb_duo','zb_reload_duo_cash':'zb_reload_duo','cash_trios':'br_trio','performance':'br_trio','cash_squads':'br_squad','victory_squad_br':'br_squad','console_cash':'console_duo','unreal_cup':'unreal_duo'}
LABELS={'br_duo':'BR デュオ','reload_duo':'Reload デュオ','reload_elite':'Reload Elite','zb_duo':'Zero Build デュオ','zb_reload_duo':'Zero Build Reload','br_trio':'BR トリオ','br_squad':'BR スクワッド','console_duo':'Console デュオ','unreal_duo':'Unreal デュオ'}
# Open-format lineups only. Championship shares br_duo but remains home-only.
MIXED_SLOTS=frozenset(('br_duo','reload_duo','zb_duo','zb_reload_duo','br_trio','br_squad'))
MIXED_EVENTS=frozenset(k for k,v in EVENT_SLOT.items() if v in MIXED_SLOTS and k!='championship_cup')
def mixed_active(s,w,slot):return slot in MIXED_SLOTS and w>=s.get('mixed_teams_start_week',10**12)
def mixed(members,ps):return any(ps[i]['home']!=ps[members[0]]['home'] for i in members[1:])
def anchor(members,ps):
 counts=Counter(ps[i]['home'] for i in members)
 if len(counts)==1:return next(iter(counts))
 best=sorted(r for r,n in counts.items() if n==max(counts.values()))
 return best[zlib.crc32('|'.join(sorted(members)).encode())%len(best)]
def travel_interest(p):
 a=p['career'].get('autonomy',{});c=p['career']
 return c.get('base_travel',p['travel_tendency'])+.45*(a.get('specialty')=='overseas')+.15*(a.get('style')=='traveler')+.10*(a.get('goal')=='overseas')+.002*p['abilities']['adaptability']
def mixed_summary(s):
 homes={p['id']:p['home'] for p in s['players']}
 return {slot:sum(any(homes[i]!=homes[m[0]] for i in m[1:]) for m,*_ in s.get('format_teams',{}).get(slot,[])) for slot in sorted(MIXED_SLOTS)}
def active(s,w):return w>=s.get('format_teams_start_week',10**12)
def prepare(s):
 s.setdefault('mixed_teams_start_week',s['week']+1)
 s['rules']['mixed_teams_v52']={'first_week':s['mixed_teams_start_week'],'slots':sorted(MIXED_SLOTS),'events':sorted(MIXED_EVENTS),'target_share':.03,'migration':'up to 20 non-user domestic teams per region and slot, once at week boundary; later natural free agents only','notes':'Fictional open lineups; stable base; individual overseas accounting; protected cups unchanged'}
 s.setdefault('format_teams_start_week',s['week']+1)
 s.setdefault('format_teams',{})
 s.setdefault('format_team_changes',[])
 s['rules']['format_teams_v37']={'first_week':s['format_teams_start_week'],'slots':SLOTS,'events':EVENT_SLOT,'scope':'same home region; independent persistent teams; qualification rosters frozen; next-week migration; simulated roles and chemistry'}
def eligible(p,slot,w):
 if not career_mode.eligible(p,w):return False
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
def form_mixed(s,w,slot,size,ps,byhome,ratings,keep,changes):
 rr=random.Random(str(s['seed'])+':mixed:'+str(w)+':'+slot)
 target=max(1,int(.03*sum(1 for p in ps.values() if eligible(p,slot,w))/size))
 budget=max(0,target-sum(mixed(rec[0],ps) for rec in keep))
 if not budget:return
 interests={i:travel_interest(ps[i]) for r in REGIONS for i in byhome[r]}
 pools={r:sorted(byhome[r],key=lambda i:(-interests[i],i))[:80] for r in REGIONS}
 taken=set()
 for _ in range(budget):
  available=[r for r in REGIONS if pools[r]]
  if len(available)<2 or sum(len(pools[r]) for r in available)<size:break
  lead_region=max(available,key=lambda r:(interests[pools[r][0]],r))
  lead=pools[lead_region].pop(0);members=[lead];regions={lead_region}
  for _ in range(size-1):
   others=[r for r in REGIONS if pools[r] and r not in regions]
   options=others or [r for r in REGIONS if pools[r]]
   candidates=[i for r in options for i in pools[r][:16]]
   member_roles={ps[m]['career']['role'] for m in members};lead_rating=ratings[lead]
   chosen=max(candidates,key=lambda i:-abs(lead_rating-ratings[i])*.65+6*interests[i]+(3 if ps[i]['career']['role'] not in member_roles else 0)+rr.uniform(-3,3))
   r=ps[chosen]['home'];pools[r].remove(chosen);members.append(chosen);regions.add(r)
  members.sort();spread=max(ratings[i] for i in members)-min(ratings[i] for i in members)
  chem=round(max(45,min(94,78-.45*spread+4*statistics.mean(ps[i]['abilities']['adaptability'] for i in members)/100+rr.gauss(0,3))),2)
  keep.append([members,chem,w,.5,0]);taken.update(members)
  changes.append({'week':w,'slot':slot,'action':'join','members':members,'mixed':True})
 for r in REGIONS:byhome[r]=[i for i in byhome[r] if i not in taken]

def update(s,w,ps):
 if not active(s,w):return
 observed=observe(s);changes=[];user_id=career_mode.active_id(s)
 qualified={tuple(sorted(t)) for t in s.get('elite_slots',[])}
 locked={i for t in qualified for i in t}
 for idx,(slot,size) in enumerate(SLOTS.items()):
  rng=random.Random(s['seed']+3700019*w+100003*idx)
  old=s['format_teams'].get(slot,[]);used=set();keep=[]
  mix=mixed_active(s,w,slot);released=set()
  if mix and w==s['mixed_teams_start_week'] and old:
   for r in REGIONS:
    candidates=[rec for rec in old if ps[rec[0][0]]['home']==r and not mixed(rec[0],ps) and user_id not in rec[0]]
    candidates.sort(key=lambda rec:(-statistics.mean(travel_interest(ps[i]) for i in rec[0]),rec[0]))
    released.update(tuple(rec[0]) for rec in candidates[:min(20,max(0,len(candidates)//50))])
  # Format-specific results, chemistry and loyalty govern retention after four weeks.
  for rec in old:
   members,chem,since,score,entries=rec;t=tuple(members)
   if not all(eligible(ps[i],slot,w) for i in t):continue
   if slot=='reload_elite' and any(i in locked for i in t) and t not in qualified:continue
   seen=observed[slot].get(t,[])
   if seen:
    avg=statistics.mean(seen);score=round(.75*score+.25*avg,4);entries+=len(seen)
    chem=round(max(35,min(99,.85*chem+.15*(62+33*avg))),2)
   # Young/unplayed teams cannot split: skip the unused exact mean.
   split=False
   if entries>0 and w-since>=4:
    loyalty=statistics.mean(ps[i]['career']['loyalty'] for i in t)
    split=rng.random()<min(.30,.025+max(0,.55-score)*.4+max(0,75-chem)*.003)*(1-.55*loyalty)
   if (split or t in released) and not (slot=='reload_elite' and t in qualified):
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
  if mix:form_mixed(s,w,slot,size,ps,byhome,ratings,keep,changes)
  for region in REGIONS:
   pool=byhome[region]
   # Bounded matching window: avoid quadratic searches through the 14,000-player roster.
   pool.sort(key=lambda i:ratings[i]+rng.uniform(-12,12))
   if user_id in pool:pool.remove(user_id);pool.append(user_id)
   while len(pool)>=size:
    lead=pool.pop();members=[lead]
    while len(members)<size:
     start=max(0,len(pool)-16)
     candidates=range(start,len(pool))
     if lead==user_id:
      candidates=sorted(range(len(pool)),key=lambda j:(abs(ratings[lead]-ratings[pool[j]]),pool[j]))[:16]
     member_roles={ps[i]['career']['role'] for i in members};partners={ps[i].get('duo_id') for i in members};lead_rating=ratings[lead]
     chosen=max(candidates,key=lambda j:-abs(lead_rating-ratings[pool[j]])*.65+(4 if ps[pool[j]]['career']['role'] not in member_roles else 0)-(18 if pool[j] in partners else 0)+rng.uniform(-8,8))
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
    t=tuple(members);byhome[anchor(t,ps) if mixed(t,ps) else ps[t[0]]['home']].append(t);chem[t]=value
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
   if mixed(members,ps):assert mixed_active(s,since,slot)
   assert 35<=chem<=99 and 1<=since<=s['week'] and 0<=score<=1 and isinstance(entries,int) and entries>=0
   used.update(members)
 return True
def detail(s,p):
 ps={q['id']:q for q in s['players']};out=[]
 for slot in SLOTS:
  for members,chem,since,score,entries in s.get('format_teams',{}).get(slot,[]):
   if p['id'] in members:
    rolemap=roles(members,ps)
    out.append({'slot':slot,'label':LABELS[slot],'members':[{'id':i,'name':ps[i]['name'],'role':rolemap[i],'home':ps[i]['home']} for i in members],'mixed':mixed(members,ps),'base_region':anchor(members,ps),'chemistry':chem,'since':since,'score':score,'entries':entries})
    break
 return out
