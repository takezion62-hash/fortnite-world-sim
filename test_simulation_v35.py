"""Compare complete match rows and RNG state against the unmodified v3.4 engine."""
import math,random,statistics,time,json
from collections import Counter
import engine,tactics,service
from engine import rating,chunks
def reference_simulate(teams,ps,r,rng,matches,cap,table,kp,mode='points',fatigue=None,tactical=False,target=None,prior=None,vr_priority=False,zero_build=False,platform_specialty=False):
 rows={t:dict(players=list(t),points=0,kills=0,vr=0,placement_sum=0,matches=[]) for t in teams}
 # Strength and fatigue are constant throughout one call.
 def mode_rating(p):
  bonus=12*(p['career'].get('sim_platform',{}).get('aptitude',1.)-1.) if platform_specialty else 0.
  if not zero_build:return rating(p)+bonus
  a=p['abilities'];return .36*a['fighting']+.30*a['rotation']+.14*a['endgame']+.10*a['consistency']+.10*a['adaptability']+bonus
 def strength(t):
  return statistics.mean(mode_rating(ps[i])+ps[i]['form']-(0 if r=='LAN' or ps[i]['home']==r else 9*(1-ps[i]['abilities']['adaptability']/160))-(fatigue or {}).get(i,0)*1.7 for i in t)+(statistics.mean(ps[i]['duo_chemistry'] for i in t)-70)*.09*(len(t)==2)
 strengths={t:strength(t) for t in teams}
 bases={t:math.exp((v-75)/21) for t,v in strengths.items()}
 if tactical:
  profiles={t:tactics.profile(t,ps) for t in teams};prior=prior or {};prior_points={t:prior.get(t,{}).get('points',0) for t in teams};prior_vr={t:prior.get(t,{}).get('vr',0) for t in teams}
  target=max(1,min(len(teams),target if target is not None else max(1,len(teams)//5)))
  for row in rows.values():row['tactics']=''
 for m in range(matches):
  if tactical:
   points={t:prior_points[t]+rows[t]['points'] for t in teams}
   played=m+int(bool(prior));cutoff=sorted(points.values(),reverse=True)[target-1] if played and teams else None
   chosen={t:tactics.choose(profiles[t],mode,kp,played,matches,points[t],cutoff,prior_vr[t]+rows[t]['vr'],vr_priority) for t in teams}
   effects={t:tactics.EFFECT[chosen[t]] for t in teams}
  for li,lobby in enumerate(chunks(teams,cap,rng),1):
   if tactical:ordered=sorted(lobby,key=lambda t:strengths[t]+effects[t][0]+rng.gauss(0,effects[t][1]),reverse=True)
   else:ordered=sorted(lobby,key=lambda t:strengths[t]+rng.gauss(0,13),reverse=True)
   # Allocate finite elimination budget; eliminated teams cannot get more than player slots removed in lobby (Reload is a proxy).
   weights=[bases[t]*(1.6-(i/max(1,len(ordered)))*.8)*(effects[t][2] if tactical else 1) for i,t in enumerate(ordered)]
   kills=Counter(rng.choices(ordered,weights=weights,k=(len(ordered)-1)*len(ordered[0])))
   for i,t in enumerate(ordered,1):
    x=rows[t];v=int(i==1);k=kills[t];pt=100*v if mode=='vr100' else v if mode=='vr' else (table[i-1] if i<=len(table) else 0)+k*kp
    x['points']+=pt;x['kills']+=k;x['vr']+=v;x['placement_sum']+=i;x['matches'].append([m+1,li,i,k,pt])
    if tactical:x['tactics']+=chosen[t]
 result=sorted(rows.values(),key=lambda x:(-x['points'],-x['vr'],-x['kills'],x['placement_sum'],x['players']))
 for i,x in enumerate(result,1):x['rank']=i
 return result

def compare(teams,ps,region,seed,matches,cap,table,kp,**kw):
 a=random.Random(seed);b=random.Random(seed)
 t=time.perf_counter();old=reference_simulate(teams,ps,region,a,matches,cap,table,kp,**kw);elapsed=time.perf_counter()-t
 t=time.perf_counter();new=engine.simulate(teams,ps,region,b,matches,cap,table,kp,**kw);fast=time.perf_counter()-t
 assert new==old and a.getstate()==b.getstate(),(region,seed,kw)
 return elapsed,fast
service.initial()
ps={p['id']:p for p in service.state['players']}
ids=list(ps)
for size in (1,2,3,4):
 teams=[tuple(ids[i:i+size]) for i in range(0,1200,size)]
 for mode in ('points','vr','vr100'):
  for tactical in (False,True):
   compare(teams,ps,'ASIA',101+size,3,100//size,engine.FN,2,mode=mode,tactical=tactical,target=26)
compare([],ps,'EU',8,3,50,engine.FN,2,tactical=True)
compare([(ids[0],)],ps,'LAN',8,3,50,engine.FN,0,tactical=True,vr_priority=True)
teams=[(i,) for i in ids[:2400]]
prior={t:{'points':i%70,'vr':i%3} for i,t in enumerate(teams)}
fatigue={i:2 for i in ids[::2]}
for region in ('EU','LAN'):
 compare(teams,ps,region,37,4,40,engine.RE,2,tactical=True,prior=prior,fatigue=fatigue,zero_build=True,platform_specialty=True)
# Same two full days, including weekly cups and selection AI, after swapping only match implementation.
import daily_engine,copy
base=service.state
base['format_teams_start_week']=10**12 # v3.4 reference has no format-specific chemistry
base['specialty_start_week']=10**12 # reference uses legacy strength arithmetic
old=copy.deepcopy(base);new=copy.deepcopy(base)
fast_fn=engine.simulate
try:
 engine.simulate=reference_simulate;daily_engine.advance(old,2)
finally:engine.simulate=fast_fn
daily_engine.advance(new,2)
assert old==new
for mode in ('points','vr'):
 times=[compare(teams,ps,'ASIA',110+i,10,100,engine.FN,2,mode=mode,tactical=True,target=600) for i in range(3)]
 before=sum(x[0] for x in times);after=sum(x[1] for x in times)
 print('SIM_V35_BENCHMARK',json.dumps(dict(mode=mode,teams=len(teams),matches=30,old_seconds=round(before,4),new_seconds=round(after,4),speedup=round(before/after,3))))
print('SIM_V35 EXACT MATCH AND RNG PASS')
