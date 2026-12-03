"""Deterministic lightweight in-match tactical policies for fictional competitors."""
from collections import Counter
CODES='APBV'
# placement adjustment, noise, elimination weight; no change to official scoring or prize rules.
EFFECT={'A':(-1.8,16.0,1.55),'P':(2.0,10.5,.70),'B':(0.,13.,1.),'V':(2.8,16.,.90)}
def profile(team,ps):
 n=len(team);risk=energy=fight=rotate=0.
 # Solo is the largest field; no style vote or Counter is needed.
 if n==1:
  p=ps[team[0]];a=p['career'].get('autonomy',{});skills=p['abilities']
  style={'fighter':'aggressive','rotation':'strategist','consistent':'patient','endgame':'closer'}.get(a.get('specialty'),a.get('style','balanced'))
  return style,(0.+a.get('risk',.5))/n,(0.+a.get('energy',100))/n,((0.+skills['fighting'])-(0.+(skills['rotation']+skills['endgame'])/2))/n
 styles=Counter()
 for i in team:
  p=ps[i];a=p['career'].get('autonomy',{});risk+=a.get('risk',.5);energy+=a.get('energy',100)
  fight+=p['abilities']['fighting'];rotate+=(p['abilities']['rotation']+p['abilities']['endgame'])/2
  specialty=a.get('specialty');style={'fighter':'aggressive','rotation':'strategist','consistent':'patient','endgame':'closer'}.get(specialty,a.get('style','balanced'))
  styles[style]+=1
 style=max(styles,key=lambda x:(styles[x],x))
 return style,risk/n,energy/n,(fight-rotate)/n
def choose(p,mode,kp,m,matches,points,cutoff,vr=0,vr_priority=False):
 style,risk,energy,skill=p
 # VR-only formats prioritize winning; later attempts cannot use points to qualify.
 if mode in ('vr','vr100') or (vr_priority and kp==0):return 'V'
 if vr_priority and (m==0 or points<cutoff):return 'V'
 if m>0 and cutoff is not None:
  gap=points-cutoff
  if gap>=6:return 'P'
  if gap<=-6 and (m>=max(1,matches//2) or risk>=.65):return 'A' if kp else 'V'
 if energy<35:return 'P'
 if style=='closer':return 'V' if m>=max(1,matches//2) or vr_priority else 'P'
 if style=='aggressive' or (skill>5 and risk>.6):return 'A' if kp else 'V'
 if style in ('strategist','patient') or (skill<-5 and risk<.55):return 'P'
 if vr_priority:return 'V'
 return 'B'
def totals(rows):
 c=Counter()
 for row in rows:c.update(row.get('tactics',''))
 return c
def check_row(row):
 if 'tactics' in row:
  assert len(row['tactics'])==len(row['matches']) and all(x in CODES for x in row['tactics'])
def event_rows(ev):
 yield from ev.get('qualifier',[])
 yield from ev.get('results',[])
 if 'stages' in ev:
  st=ev['stages']
  for heat in st['heats']:yield from heat['results']
  yield from st['lcq'];yield from st['lcl']
def learn(ps,events):
 # Compact career aggregates; update each event exactly once when finalized.
 for ev in events:
  for row in event_rows(ev):
   codes=row.get('tactics','')
   if not codes:continue
   counts=Counter(codes)
   for i in row['players']:
    c=ps[i]['career'];a=c.setdefault('match_tactics',{})
    for k,v in counts.items():a[k]=a.get(k,0)+v
