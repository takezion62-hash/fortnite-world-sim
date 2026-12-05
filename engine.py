"""Offline fictional competitive simulator v0.4. python ... SAVE --weeks 1 --out NEXT.json"""
import argparse, json, random, math, statistics, copy
import ai
import tactics
import autonomous
import career_mode
import division_v12 as dv
from collections import Counter, defaultdict
from pathlib import Path
R=('EU','NAC','NAW','BR','ASIA','ME','OCE'); ORDER=('OCE','ASIA','ME','EU','BR','NAC','NAW')
small=[16000,12000,8000,6000,4000,2000,1800,1600,1400,1200]+[1000]*10+[500]*10+[400]*10+[200]*10
mid=[30000,15000,10000,8000,6000,5000,4000,3500,3000,2500]+[2000]*10+[1500]*10+[1000]*10+[500]*10
major={r:small if r in ('ASIA','ME','OCE') else mid for r in R}
major.update(EU=[120000,80000,60000,50000,40000,30000,25000,20000,18000,16000,14000,12000,10000,8000,6000,5500,5000,4500,4000,3500]+[3000]*10+[2000]*10+[1000]*10,NAC=[100000,50000,40000,30000,25000,20000,16000,14000,12000,10000,9000,8000,7000,6000,5000,4500,4000,3500,3000,2500]+[2000]*10+[1500]*10+[750]*10)
major={r:[v//2 for v in vals] for r,vals in major.items()}
cash={r:([2400,1200,800,680,520]+[320]*5+[160]*5) if r in ('ASIA','ME','OCE') else ([3000,1800,1200,1020,780]+[480]*5+[240]*5+[120]*5) for r in R}
cash.update(EU=[8000,4800,3200,2240,1760]+[1280]*5+[640]*5+[320]*5+[160]*5,NAC=[5000,3000,2000,1400,1100]+[800]*5+[400]*5+[200]*5+[100]*5)
reload={r:[7000,4000,3000,2000,1500,1250,1000,750,500,400]+[300]*10+[200]*20 for r in R}
reload.update(EU=[60000,40000,25000,15000,12500,10000,9000,8000,6000,5000,4000,3000,2500,2000,1500]+[1250]*5+[1000]*5+[750]*15,NAC=[50000,30000,20000,10000,8000,6000,5000,4000,3000,2500,2000,1750,1500,1250,1000]+[750]*5+[500]*5+[400]*15,BR=[15000,10000,7500,5000,4000,3000,2000,1500,1000,750]+[500]*10+[300]*20,NAW=[12500,8000,6000,4000,3000,2000,1500,1250,1000,750]+[500]*10+[300]*20)
world=[200000,120000,80000,60000,50000,40000,35000,30000,25000,20000,19000,18000,17000,16000,15000,14000,13000,12000,11000,10000]+[9000]*5+[8000]*5+[7000]*5+[6000]*5+[5000]*5+[4000]*5
BR=[60,53,49]+list(range(47,0,-1)); FN=[65,56,52,48,44,40]+list(range(38,0,-2)); RE=[60,54,50,46,43,40,37,34,31,28,25,23,21,19,17,15]+list(range(14,0,-1))
SOURCES={'major':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-championship-series-fncs-2026-official-rules?region=NAC','victory':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-victory-cups-chapter-7-season-4-official-rules?region=NAC','cash':'https://www.fortnite.com/news/fortnite-solo-cash-cups-chapter-6-season-2-official-rules?lang=en-US','reload':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-championship-series-fncs-solos-reload-2026-official-rules?region=NAC','world':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-global-championship-2026-official-rules?region=NAC'}
QUOTAS={r:9 if r=='EU' else 6 if r=='NAC' else 2 for r in R}
CAPS={'victory_br':dict(zip(R,[80,65,40,40,40,40,40])),'victory_reload':dict(zip(R,[64,48,32,32,32,32,32])),'victory_duo_reload':dict(zip(R,[32,24,16,16,16,16,16])),'cash':{r:60 for r in R}}
OFFICIAL={'victory_br':dict(zip(R,[4000,2000,800,800,800,800,800])),'victory_reload':dict(zip(R,[1600,800,320,320,320,320,320])),'victory_duo_reload':dict(zip(R,[300,300,120,120,120,120,120])),'cash':{r:600 for r in R}}
def rating(p):
 a=p['abilities'];return sum(a[k]*v for k,v in zip(('fighting','rotation','endgame','consistency','adaptability'),(.29,.27,.23,.15,.06)))
def migrate(s):
 assert s['version']=='0.2' and s['week']==0 and len(s['players'])==700 and all(p['total']==0 for p in s['players'])
 s=copy.deepcopy(s);s['version']='0.3';s.pop('region_pools',None);s.pop('prize_percentages',None)
 s['rules'].update({'prize_rules':'official historical tables; mixed-year fantasy calendar','competition_model':'per-match stochastic placement/elimination model, compressed tracked-only qualification','season_weeks':12,'sources':SOURCES,'calendar':{'victory_br':list(range(1,13)),'victory_reload':[1,3,5,7,9,11],'victory_duo_reload':[2,4,6,8,10,12],'cash':[1,3,5,7,9,11],'major':[4,8],'reload':[10],'world':[12]},'official_qualifier_caps':OFFICIAL,'sim_qualifier_caps':CAPS,'major_qualification':'50 home duos directly seeded; no heats until roster expands','world_qualification':'9 EU,6 NAC,2 each other region per Major; already qualified skip to next rank; adapted format','away':'up to one extra region per open cup; fatigue; no FNCS travel; LAN separate','reload_qualifier':'compressed single preliminary stage top 40; no heats/LCQ','reload_victory_scoring':'proxy FNCS Reload placement and 2 per elimination; actual in-game not verified'})
 for k in ['solo_event_per_region_per_week','duo_event_weeks','duo_pool_multiplier']:s['rules'].pop(k,None)
 s['prize_each_tables']={'major':major,'cash':cash,'reload':reload,'world':{'LAN':world}};s['world_slots']=[]
 for p in s['players']:p.update(lan=0,vr=0,by_event={},by_region={})
 return s

def chunks(a,n,rng):
 a=list(a);rng.shuffle(a);k=math.ceil(len(a)/n);return [a[i::k] for i in range(k)] if k else []

def simulate(teams,ps,r,rng,matches,cap,table,kp,mode='points',fatigue=None,tactical=False,target=None,prior=None,vr_priority=False,zero_build=False,platform_specialty=False,team_chemistry=None):
 # Dense round-local indices replace repeated tuple hashing in the match loop.
 # Keep original team order (including duplicate inputs' historical semantics).
 unique=list(dict.fromkeys(teams))
 indices=list(range(len(unique)))
 if len(unique)!=len(teams):
  lookup={t:i for i,t in enumerate(unique)};indices=[lookup[t] for t in teams]
 rows=[dict(players=list(t),points=0,kills=0,vr=0,placement_sum=0,matches=[]) for t in unique]
 # Preserve the legacy arithmetic and random draw order. Singleton means are exact.
 fatigue=fatigue or {}
 def mode_rating(p):
  bonus=12*(p['career'].get('sim_platform',{}).get('aptitude',1.)-1.) if platform_specialty else 0.
  if not zero_build:return rating(p)+bonus
  a=p['abilities'];return .36*a['fighting']+.30*a['rotation']+.14*a['endgame']+.10*a['consistency']+.10*a['adaptability']+bonus
 def individual(i):
  p=ps[i];return mode_rating(p)+p['form']-(0 if r=='LAN' or p['home']==r else 9*(1-p['abilities']['adaptability']/160))-fatigue.get(i,0)*1.7
 def strength(t):
  n=len(t);reload=table is RE or table is ELITE_FINAL_TABLE
  def specialized(i):
   p=ps[i];return individual(i)+autonomous.specialty_strength(p,n,reload,zero_build,r!='LAN' and p['home']!=r)
  if n==1:return specialized(t[0])+0.
  if team_chemistry is not None:return statistics.mean(specialized(i) for i in t)+(team_chemistry.get(tuple(sorted(t)),70)-70)*.09
  return statistics.mean(specialized(i) for i in t)+(statistics.mean(ps[i]['duo_chemistry'] for i in t)-70)*.09*(n==2)
 strengths=[strength(t) for t in unique]
 bases=[math.exp((v-75)/21) for v in strengths]
 # VR-only formats (including zero-KP knockout) always select V in tactics.choose.
 # Avoid constructing profiles, score cutoffs and effect dictionaries for those rounds.
 fixed_v=tactical and (mode in ('vr','vr100') or (vr_priority and kp==0))
 dynamic=tactical and not fixed_v
 if dynamic:
  profiles=[tactics.profile(t,ps) for t in unique];prior=prior or {};prior_points=[prior.get(t,{}).get('points',0) for t in unique];prior_vr=[prior.get(t,{}).get('vr',0) for t in unique]
  target=max(1,min(len(teams),target if target is not None else max(1,len(teams)//5)))
 if tactical:
  for row in rows:row['tactics']=''
 # Lobby sizes are stable over matches; cache exact placement multipliers by size.
 placement_weights={}
 v_effect=tactics.EFFECT['V']
 table_len=len(table)
 for m in range(matches):
  if dynamic:
   points=[p+row['points'] for p,row in zip(prior_points,rows)]
   played=m+int(bool(prior));cutoff=sorted(points,reverse=True)[target-1] if played and teams else None
   chosen=[tactics.choose(profile,mode,kp,played,matches,point,cutoff,pvr+row['vr'],vr_priority) for profile,point,pvr,row in zip(profiles,points,prior_vr,rows)]
   effects=[tactics.EFFECT[code] for code in chosen]
  # Shuffle and sort identical population positions; choices use identical weights
  # and random draws. Only the temporary representation differs.
  for li,lobby in enumerate(chunks(indices,cap,rng),1):
   if dynamic:ordered=sorted(lobby,key=lambda t:strengths[t]+effects[t][0]+rng.gauss(0,effects[t][1]),reverse=True)
   elif fixed_v:ordered=sorted(lobby,key=lambda t:strengths[t]+v_effect[0]+rng.gauss(0,v_effect[1]),reverse=True)
   else:ordered=sorted(lobby,key=lambda t:strengths[t]+rng.gauss(0,13),reverse=True)
   n=len(ordered)
   factors=placement_weights.get(n)
   if factors is None:
    factors=tuple(1.6-(i/max(1,n))*.8 for i in range(n));placement_weights[n]=factors
   if dynamic:weights=[bases[t]*factor*effects[t][2] for t,factor in zip(ordered,factors)]
   elif fixed_v:weights=[bases[t]*factor*v_effect[2] for t,factor in zip(ordered,factors)]
   else:weights=[bases[t]*factor for t,factor in zip(ordered,factors)]
   kills=Counter(rng.choices(ordered,weights=weights,k=(n-1)*len(unique[ordered[0]])))
   for i,t in enumerate(ordered,1):
    x=rows[t];v=int(i==1);k=kills[t];pt=100*v if mode=='vr100' else v if mode=='vr' else (table[i-1] if i<=table_len else 0)+k*kp
    x['points']+=pt;x['kills']+=k;x['vr']+=v;x['placement_sum']+=i;x['matches'].append([m+1,li,i,k,pt])
    if fixed_v:x['tactics']+='V'
    elif dynamic:x['tactics']+=chosen[t]
 result=sorted(rows,key=lambda x:(-x['points'],-x['vr'],-x['kills'],x['placement_sum'],x['players']))
 for i,x in enumerate(result,1):x['rank']=i
 return result

def knockout(teams,ps,r,rng,games,kp,tactical=False,target=None):
    # One fixed lobby, qualified winners are removed immediately; retain full per-match records.
    active=list(teams);rows={t:dict(players=list(t),points=0,kills=0,vr=0,placement_sum=0,matches=[]) for t in teams};winners=[]
    if tactical:
        for row in rows.values():row['tactics']=''
    for m in range(1,games+1):
        result=simulate(active,ps,r,rng,1,50,FN,kp,tactical=tactical,target=target,prior=rows if m>1 else None,vr_priority=True)
        winner=next(tuple(x['players']) for x in result if x['vr']);winners.append(winner)
        for x in result:
            t=tuple(x['players']);row=rows[t];_,li,pl,k,pt=x['matches'][0];pt=1000 if pl==1 else pt
            row['points']+=pt;row['kills']+=k;row['vr']+=int(pl==1);row['placement_sum']+=pl;row['matches'].append([m,li,pl,k,pt])
            if tactical:row['tactics']+=x['tactics']
        active.remove(winner)
    ordered=sorted(rows.values(),key=lambda x:(-x['points'],-x['vr'],-x['kills'],x['placement_sum']/len(x['matches']),x['players']))
    for rank,x in enumerate(ordered,1):x['rank']=rank
    return ordered,winners

def major_path(teams,ps,r,rng):
    big=r in ('EU','NAC');groups=3 if big else 2;slots=10 if big else 18;last=5 if big else 4
    # Preserve real qualification quotas, compress field size; keep some teams outside heats.
    heat_count=min(groups*50, max(groups*(5+slots+1),int(len(teams)*.85)//groups*groups))
    assert heat_count<=len(teams) and len(teams)>=50
    q=simulate(teams,ps,r,rng,22,50,FN,2);seed=[[] for _ in range(groups)]
    for idx,x in enumerate(q[:heat_count]):
        k=idx%groups;g=k if (idx//groups)%2==0 else groups-1-k;seed[g].append(tuple(x['players']))
    heats=[];qualified=[]
    for idx,ts in enumerate(seed,1):
        res,vr=knockout(ts,ps,r,rng,5,3);points=[tuple(x['players']) for x in res if not x['vr']][:slots];qualified+=vr+points
        heats.append({'heat':idx,'results':res,'vr_qualified':[list(t) for t in vr],'points_qualified':[list(t) for t in points]})
    qualified_set=set(qualified)
    remaining=[t for t in teams if t not in qualified_set];lcq=simulate(remaining,ps,r,rng,11,50,FN,1)
    lcl,vr=knockout([tuple(x['players']) for x in lcq[:50]],ps,r,rng,last,0);qualified+=vr
    assert len(set(qualified))==len(qualified)==50
    final=simulate(qualified,ps,r,rng,12,50,FN,4)
    return q,{'heats':heats,'lcq':lcq,'lcl':lcl,'lcl_qualified':[list(t) for t in vr],'play_in_cutoff':heat_count},final

def validate_major(e):
    st=e['stages'];r=e['region'];big=r in ('EU','NAC');groups=3 if big else 2;slots=10 if big else 18;last=5 if big else 4
    def ids(rows):return {tuple(x['players']) for x in rows}
    def check_rows(rows,kp,games,knock=False):
        for rank,x in enumerate(rows,1):
            ms=x['matches'];assert x['rank']==rank and len(ms)<=games and len(ms)>0
            assert x['vr']==sum(m[2]==1 for m in ms) and x['kills']==sum(m[3] for m in ms) and x['points']==sum(m[4] for m in ms)
            for m in ms:assert m[4]==(1000 if knock and m[2]==1 else (FN[m[2]-1] if m[2]<=len(FN) else 0)+m[3]*kp)
            if knock:assert x['vr']<=1 and (not x['vr'] or ms[-1][2]==1)
            else:assert len(ms)==games
    ent={tuple(t) for t in e['entrants']};assert ids(e['qualifier'])==ent;check_rows(e['qualifier'],2,22)
    seed=set();qualified=set();assert len(st['heats'])==groups
    for h in st['heats']:
        rows=h['results'];hs=ids(rows);assert not seed&hs;seed|=hs;check_rows(rows,3,5,True)
        vr={tuple(t) for t in h['vr_qualified']};points={tuple(t) for t in h['points_qualified']};assert len(vr)==5 and len(points)==slots and vr=={tuple(x['players']) for x in rows if x['vr']} and points==ids([x for x in rows if not x['vr']][:slots]);qualified|=vr|points
    assert seed==ids(e['qualifier'][:st['play_in_cutoff']]);assert ids(st['lcq'])==ent-qualified;check_rows(st['lcq'],1,11)
    assert ids(st['lcl'])==ids(st['lcq'][:50]);check_rows(st['lcl'],0,last,True);vr={tuple(t) for t in st['lcl_qualified']};assert len(vr)==last and vr=={tuple(x['players']) for x in st['lcl'] if x['vr']};qualified|=vr
    assert len(qualified)==50 and ids(e['results'])==qualified;check_rows(e['results'],4,12)

# v0.9: compressed fictional league and additional tournament calendar.
DIV_WEEKS=(1,2,5,6,9,10)
PRACTICE_WEEKS=(3,7,11)
PERF_WEEKS=(2,6,10,11)
EXTRA_KINDS=('division1','division2','division3','practice','performance')
PRACTICE_PTS=[65,56,52,48,44]+list(range(40,0,-2))
practice_small=[500,250,125,100,75]+[50]*15
practice_mid=[750,500,250,150,100]+[75]*5+[50]*10
practice={r:practice_mid if r in ('NAW','BR') else practice_small for r in R}
practice.update(EU=[2500,1250,625,500,375]+[250]*2+[200]*3+[150]*10+[100]*20,NAC=[1500,750,450,300,225]+[188]*2+[150]*3+[113]*10+[75]*20)
def prepare_extra(s):
 if 'extra_start_week' not in s:
  s['extra_start_week']=s['week']+1
 s['prize_each_tables']['practice']=practice
 # Existing division values are unchanged; only sort regions needing migration.
 groups={r:[] for r in R}
 for p in s['players']:groups[p['home']].append(p)
 for players in groups.values():
  if all('division' in p for p in players):continue
  players.sort(key=lambda p:(-rating(p),p['id']))
  for i,p in enumerate(players):
   p.setdefault('division',1 if i<max(100,int(len(players)*.4)) else 2 if i<max(100,int(len(players)*.4))+(len(players)-max(100,int(len(players)*.4)))//2 else 3)
 s['rules']['extra_events']='Game-adapted Division 1/2/3, weekly promotion/relegation, Practice, Performance Evaluation; historic prizes approximate rounded dollar tables; new events begin at extra_start_week, no retroactive results.'
 return s
def extra_schedule():
 return dict(division1=list(DIV_WEEKS),division2=list(DIV_WEEKS),division3=list(DIV_WEEKS),practice=list(PRACTICE_WEEKS),performance=list(PERF_WEEKS))

# v2.9: additional historically grounded cups. Calendar dates and in-game-only scoring are modeled.
CUP_SOURCES={
 'victory_duo_br':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-victory-cups-chapter-7-season-1-official-rules?region=NAC',
 'victory_squad_br':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-squads-victory-cup-chapter-7-mini-season-official-rules?region=NAC',
 'zb_duo_cash':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-zero-build-cups-chapter-7-season-3-official-rules?region=NAC',
 'zb_reload_duo_cash':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-zero-build-reload-cash-cups-chapter-7-mini-season-official-rules?region=NAC'}
# size, lobby, qualifier matches, final matches, per-player VR prize, weeks, day, mode
MORE_CUPS={
 'victory_duo_br':(2,50,7,3,100,(3,7,11),0,'BR'),
 'victory_squad_br':(4,25,8,3,50,(2,6,10),0,'BR'),
 'zb_duo_cash':(2,50,10,6,0,(3,7,11),5,'ZB'),
 'zb_reload_duo_cash':(2,20,12,6,0,(2,6,10),5,'ZB Reload')}
MORE_CAPS={
 'victory_duo_br':{r:1000 if r in ('EU','NAC') else 500 for r in R},
 'victory_squad_br':{r:300 if r=='EU' else 200 if r=='NAC' else 120 for r in R},
 'zb_duo_cash':{r:50 for r in R},
 'zb_reload_duo_cash':{r:20 for r in R}}
ZB_TEAM_PRIZES={r:([1200,900,600,400,300,200,200,200] if r in ('EU','NAC') else [600,500,400,300,200]) for r in R}
MORE_PRIZES={k:{r:[v//2 for v in ZB_TEAM_PRIZES[r]] for r in R} for k in ('zb_duo_cash','zb_reload_duo_cash')}
# RES 2026 regional final / LAN prize schedules (per player).
ELITE_WEEKS=(2,4,6,8)
ELITE_QUOTAS={r:3 if r=='EU' else 2 if r=='NAC' else 1 for r in R}
ELITE_FINAL_TABLE=[60,50,45,40,35,30,27,24,21,18,15,12,9,6,3]
_ELITE_SMALL=[3000,2000,1500,1200,1000,800,700,600,500,400]+[300]*10
_ELITE_MED=[6000,4000,3000,2000,1800,1600,1400,1200,1000,800]+[600]*5+[500]*5
_ELITE_EU=[30000,20000,14000,10000,8000,7000,6000,5000,4000,3000]+[2000]*5+[1000]*5
_ELITE_NAC=[20000,14000,10000,8000,6000,4000,3000,2500,2000,1500]+[1000]*5+[500]*5
ELITE_PRIZES={r:[x//2 for x in (_ELITE_EU if r=='EU' else _ELITE_NAC if r=='NAC' else _ELITE_MED if r in ('BR','NAW') else _ELITE_SMALL)] for r in R}
ELITE_WORLD_PRIZES=[x//2 for x in [260000,150000,90000,60000,45000,35000,30000,28000,26000,24000,22000,20000,18000,16000,15000,14000,13000,12000,11000,10000,9500,9000,8500,8000,7500,7000,6500,6000,5500,5000,4500,4000,3500,3000,2500,2500,2250,2250,2000,2000]]
ELITE_SOURCES={'reload_elite':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/reload-elite-series-official-rules?region=NAC','reload_world':'https://ewc-web.prod.esf-systems.com/en/competitions/2026/fortnite'}
# v3.1: historical platform cups, a single-round Unreal Cup and a modeled Championship Cup.
# size, lobby, qualifying matches, final matches, VR prize, weeks, day, game mode
PLATFORM_CUPS={
 'mobile_series':(1,16,8,6,0,(3,7,11),0,'Blitz ZB'),
 'console_cash':(2,50,10,6,0,(3,7,11),0,'BR'),
 'console_victory':(1,100,8,3,100,(3,7,11),0,'ZB'),
 'unreal_cup':(2,50,0,10,0,(11,),0,'BR'),
 'championship_cup':(2,50,10,6,0,(11,),0,'BR')}
PLATFORM_CAPS={'mobile_series':{r:16 for r in R},'console_cash':{r:50 for r in R},'console_victory':{r:2000 if r in ('EU','NAC') else 1000 for r in R},'championship_cup':{r:50 for r in R}}
_MS=[1200,1000,800,700]+[600]*2+[500]*2+[400]*2+[300]*2+[250]*2+[200]*2
_ML=[1500,1200,1000,900,800,750,700,650]+[600]*2+[500]*2+[400]*2+[300]*2
_CS=[650,450,300,250,200]
_CM=[500,400]+[300]*3+[250]*2+[200]
_CL=[1950,1400,1300,1200,1100,1000,800,500,400,350]+[250]*5
_US=[5000,3000,2000,1500,1000]+[600]*5+[400]*40+[200]*50+[100]*150
_UM=[8000,4000,2000,1500,1000]+[600]*5+[400]*40+[300]*50+[200]*100+[100]*300
_UE=[20000,10000,5000,4000,3000]+[2000]*5+[1000]*40+[500]*50+[200]*900+[100]*1000
_UN=[16000,8000,4000,3000,2000]+[1600]*5+[800]*40+[400]*50+[200]*500+[100]*600
PLATFORM_PRIZES={
 'mobile_series':{r:_ML if r in ('EU','NAC') else _MS for r in R},
 'console_cash':{r:[x//2 for x in (_CL if r in ('EU','NAC','NAW') else _CM if r in ('ASIA','BR') else _CS)] for r in R},
 'unreal_cup':{r:[x//2 for x in (_UE if r=='EU' else _UN if r=='NAC' else _UM if r in ('NAW','BR') else _US)] for r in R},
 'championship_cup':{r:[x//2 for x in cash[r]] for r in R}}
PLATFORM_SOURCES={
 'mobile_series':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-mobile-series-chapter-7-official-rules?region=NAC',
 'console_cash':'https://www.fortnite.com/news/console-cash-cups-chapter-5-season-2-official-rules',
 'console_victory':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/fortnite-victory-cups-chapter-7-season-4-official-rules?region=NAC',
 'unreal_cup':'https://www.fortnite.com/competitive/rules-guidelines/rules-library/1-million-dollar-unreal-cup-chapter-7-season-1-official-rules?region=NAC',
 'championship_cup':None}
def platform_pool(kind,r):
 size,lobby,q,f,vr,*_=PLATFORM_CUPS[kind]
 return size*vr*f*math.ceil(PLATFORM_CAPS[kind][r]/lobby) if vr else size*sum(PLATFORM_PRIZES[kind][r])
# v3.2: weekly recurring cups, without rewriting legacy calendars or results.
WEEKLY_KINDS=frozenset(('victory_br','victory_reload','victory_duo_reload','cash','cash_duos','cash_trios','cash_squads','victory_duo_br','victory_squad_br','zb_duo_cash','zb_reload_duo_cash','mobile_series','console_cash','console_victory','performance'))
def scheduled(s,w,kind,legacy):
 return (kind in WEEKLY_KINDS and w>=s.get('weekly_cups_start_week',10**12)) or (w-1)%12+1 in legacy
def more_pool(kind,r):
 size,lobby,q,f,vr,*_=MORE_CUPS[kind]
 return size*vr*f*math.ceil(MORE_CAPS[kind][r]/lobby) if vr else size*sum(MORE_PRIZES[kind][r])

# V4.0 fictional prize boost; original tables remain for historical validation.
BOOST_CASH=frozenset(('cash','cash_duos','cash_trios','cash_squads','zb_duo_cash','zb_reload_duo_cash','console_cash'))
BOOST_KINDS=BOOST_CASH|{'victory_squad_br'}
def boost_active(s,w,kind):
 return kind in BOOST_KINDS and w>=s.get('prize_boost_start_week',10**12)
def boost_value(amount):return (3*amount+1)//2
def event_prizes(kind,prizes,boosted=False):
 return [boost_value(x) for x in prizes] if boosted and kind in BOOST_CASH else prizes
def event_money(kind,x,prizes,boosted=False):
 if boosted and kind=='victory_squad_br':return 100*x['vr']
 if boosted and kind in BOOST_CASH:
  return boost_value(prizes[x['rank']-1]) if x['rank']<=len(prizes) else 0
 if kind in PLATFORM_CUPS and PLATFORM_CUPS[kind][4]:return PLATFORM_CUPS[kind][4]*x['vr']
 if kind in MORE_CUPS and MORE_CUPS[kind][4]:return MORE_CUPS[kind][4]*x['vr']
 if kind=='performance':return 400*x['vr']
 if kind.startswith('victory'):return 100*x['vr']
 return prizes[x['rank']-1] if x['rank']<=len(prizes) else 0
def division_groups(teams,ps):
 # Rebuild balanced tiers around persistent individual qualification when partners change.
 ordered=sorted(teams,key=lambda t:(max(ps[i]['division'] for i in t),-statistics.mean(rating(ps[i]) for i in t),t))
 n=len(ordered);d1=min(n-12,max(60,int(n*.4))) if n>=15 else max(1,n-2)
 d2=(n-d1)//2
 groups=[ordered[:d1],ordered[d1:d1+d2],ordered[d1+d2:]]
 for level,ts in enumerate(groups,1):
  for t in ts:
   for i in t:ps[i]['division']=level
 return groups
def run_extras(s,w,sw,ps,duos,home,record,events):
 if w<s.get('extra_start_week',10**12):return
 # Separate RNG: existing event outcomes are not perturbed by extra event simulation.
 rng=random.Random(s['seed']+900019*w)
 groups={}
 if sw in DIV_WEEKS:dv.run(s,w,ps,duos,record,events,simulate,FN,rating)
 if sw in PRACTICE_WEEKS:
  groups={r:[[t for t in duos[r] if all(ps[i]['regional_divisions'][r]==1 for i in t)],[],[]] for r in R}
 def assign(src):
  assigned={r:list(src[r]) for r in R}
  for r in R:
   for t in src[r]:
    if rng.random()<statistics.mean(ps[i]['travel_tendency'] for i in t):
     assigned[rng.choice([x for x in R if x!=r])].append(t)
  return assigned
 if sw in PRACTICE_WEEKS:
  assigned=assign({r:groups[r][0] for r in R})
  for r in ORDER:
   ts=assigned[r]
   if not ts:continue
   q=simulate(ts,ps,r,rng,8,50,FN,2)
   f=simulate([tuple(x['players']) for x in q[:50]],ps,r,rng,6,50,PRACTICE_PTS,4)
   record('practice',r,ts,q,f,practice[r])
 if sw in PERF_WEEKS:
  trios={}
  for r in R:
   ids=[t[0] for t in home[r]]
   ids.sort(key=lambda i:rating(ps[i])+rng.uniform(-18,18),reverse=True)
   trios[r]=[tuple(ids[i:i+3]) for i in range(0,len(ids)-2,3)]
  assigned=assign(trios)
  for r in ORDER:
   ts=assigned[r];q=simulate(ts,ps,r,rng,8,33,FN,2)
   f=simulate([tuple(x['players']) for x in q[:26]],ps,r,rng,4,33,FN,0,mode='vr100')
   record('performance',r,ts,q,f,[])

# v1.4: proportional qualification capacity, with historical event-specific limits.
VICTORY_LOBBIES={'victory_br':100,'victory_reload':40,'victory_duo_reload':20}
VICTORY_PERCENT={'victory_br':65,'victory_reload':60,'victory_duo_reload':60}
# V3.8: change only the standard ranking final and Performance Evaluation.
# Victory, Unreal, Reload and Mobile formats remain untouched.
FINAL_100={'cash':100,'performance':33}
def final100_active(s,w,kind):
 return kind in FINAL_100 and w>=s.get('final100_start_week',10**12)
def final100_cap(s,w,kind,legacy):
 return FINAL_100[kind] if final100_active(s,w,kind) else legacy
def victory_caps(s,week=None):
 counts=Counter(p['home'] for p in s['players'] if (not career_mode.retired(p,s['week']) if week is None else career_mode.eligible(p,week)))
 out={k:dict(v) for k,v in CAPS.items()}
 for kind,cap in VICTORY_LOBBIES.items():
  for r in R:
   home=counts[r]//2 if kind=='victory_duo_reload' else counts[r]
   target=(home*VICTORY_PERCENT[kind]+100*cap-1)//(100*cap)*cap
   out[kind][r]=max(CAPS[kind][r],target)
 return out
def prepare_victory(s):
 s.setdefault('victory_v14_start',s['week']+1)
 s['rules']['victory_v14']={'basis':'home roster team count; round upward to full lobby','percent':dict(VICTORY_PERCENT),'final_games':3,'prize_per_player_per_vr':100,'historical_limits':'stored per event; legacy events retain old limits','qualification':'top ranked qualifiers, overseas participation retained; no guaranteed individual prizes'}
 return s

def advance(s,weeks):
 assert s['version']=='0.5';ps={p['id']:p for p in s['players']}
 for _ in range(weeks):
  w=s['week']+1;season=(w-1)//12+1;sw=(w-1)%12+1;rng=random.Random(s['seed']+104729*w);events=[]
  if sw==1:s['world_slots']=[]
  ai.tick(s,w)
  for p in ps.values():p['weekly'].append(0)
  home={r:[(p['id'],) for p in ps.values() if p['home']==r] for r in R};duos={r:[(p['id'],p['duo_id']) for p in ps.values() if p['home']==r and p['duo_id'] and p['id']<p['duo_id']] for r in R}
  def record(kind,r,entrants,qual,fin,prizes=None):
   n=len(entrants[0]);paid=0;final_ids={tuple(x['players']) for x in fin}
   for x in fin:
    money=event_money(kind,x,prizes or [])
    x['prize_each']=money;x['team_prize']=money*n;paid+=money*n
    for pid in x['players']:
     p=ps[pid];p['total']+=money;p['weekly'][-1]+=money;p['vr']+=x['vr'];p['wins']+=int(x['rank']==1 and not kind.startswith('victory'))
     p['by_event'][kind]=p['by_event'].get(kind,0)+money;p['by_region'][r]=p['by_region'].get(r,0)+money
     if r=='LAN':p['lan']+=money
     elif p['home']!=r:p['overseas']+=money
   for t in entrants:
    for pid in t:ps[pid]['events_played']+=1
   events.append(dict(id=f'W{w:04}-{r}-{kind}',kind=kind,region=r,format={1:'solo',2:'duo',3:'trio'}[n],entrants=[list(t) for t in entrants],qualifier=qual,results=fin,pool=paid))
  expanded_caps=victory_caps(s) if w>=s.get('victory_v14_start',10**12) else CAPS
  def open_cup(kind):
   duo=kind=='victory_duo_reload';rel='reload' in kind;src=duos if duo else home;assigned={r:list(src[r]) for r in R};fatigue=Counter()
   for r in R:
    for t in src[r]:
     if rng.random()<statistics.mean(ps[i]['travel_tendency'] for i in t):
      dest=rng.choice([x for x in R if x!=r]);assigned[dest].append(t)
   for r in ORDER:
    ents=assigned[r];cap=20 if duo else 40 if rel else 100;table=RE if rel else BR
    q=simulate(ents,ps,r,rng,8 if kind!='cash' else 10,cap,table,2,fatigue=fatigue)
    limit=expanded_caps[kind][r];finals=[tuple(x['players']) for x in q[:limit]];f=simulate(finals,ps,r,rng,10 if kind=='cash' else 3,cap,table,3,mode='points' if kind=='cash' else 'vr',fatigue=fatigue)
    record(kind,r,ents,q,f,cash[r] if kind=='cash' else None)
    if kind in VICTORY_LOBBIES and w>=s.get('victory_v14_start',10**12):
     events[-1].update(victory_rules=2,qualifier_cap=limit,final_lobby_size=cap)
    for t in ents:
     for i in t:fatigue[i]+=1
  for kind in ('victory_br','victory_reload','victory_duo_reload','cash'):
   if sw in s['rules']['calendar'][kind]:open_cup(kind)
  if sw in (4,8):
   already={tuple(t) for t in s['world_slots']}
   for r in R:
    q,stages,f=major_path(duos[r],ps,r,rng);record('major',r,duos[r],q,f,major[r]);events[-1]['stages']=stages;new=[tuple(x['players']) for x in f if tuple(x['players']) not in already][:QUOTAS[r]];s['world_slots'] += [list(t) for t in new]
  if sw==10:
   for r in R:
    q=simulate(home[r],ps,r,rng,12,40,RE,2);f=simulate([tuple(x['players']) for x in q[:40]],ps,r,rng,10,40,RE,5);record('reload',r,home[r],q,f,reload[r])
  if sw==12:
   assert len(s['world_slots'])==50;ents=[tuple(t) for t in s['world_slots']];f=simulate(ents,ps,'LAN',rng,12,50,FN,4);record('world','LAN',ents,[],f,world)
  run_extras(s,w,sw,ps,duos,home,record,events)
  s.update(week=w,season=season,week_in_season=sw);s['weeks'].append(dict(week=w,season=season,week_in_season=sw,events=events))
 validate(s);ai.validate_careers(s);return s

# v1.7: fictional team cash cups, separate from the historical solo table.
TEAM_CASH={'cash_duos':(2,50,25,(1,4,7,10)),'cash_trios':(3,33,20,(2,5,8,11)),'cash_squads':(4,25,15,(3,6,9,12))}
TEAM_CASH_PRIZES={kind:{r:[max(50,cash[r][min(i,len(cash[r])-1)]//2) for i in range(paid)] for r in R} for kind,(_,_,paid,_) in TEAM_CASH.items()}

def validate(s,previous=None,repair_aggregates=False,progress=None):
 assert not repair_aggregates or previous is None
 differences=Counter();changed_players=0;old_total=0;old_appear=0
 ps={p['id']:p for p in s['players']};assert len(ps)==len(s['players'])==s['roster_size'] and s['week']==len(s['weeks']);tot=Counter();away=Counter();lan=Counter();wt=Counter();vr=Counter();wins=Counter();appear=Counter();bykind=defaultdict(Counter);byregion=defaultdict(Counter);eventids=set()
 start=0;skip=0;previous_events=0;prefix_weeks=0;previous_players={};previous_ids=set()
 if previous is not None:
  # The prior state has already been validated. Its completed events are immutable.
  assert previous['week']<=s['week'] and len(previous['players'])==len(ps)
  prefix_weeks=max(0,previous['week']-1)
  for p in previous['players']:
   i=p['id'];assert i in ps;previous_players[i]=p
   tot[i]=p['total'];away[i]=p['overseas'];lan[i]=p['lan'];vr[i]=p['vr'];wins[i]=p['wins'];appear[i]=p['events_played']
   bykind[i].update(p['by_event']);byregion[i].update(p['by_region'])
   # Earlier weeks are verified by a list comparison, not millions of Counter entries.
   if previous['week']:wt[i,previous['week']]=p['weekly'][-1]
  previous_events=sum(w.event_count if hasattr(w,'event_count') else len(w['events']) for w in previous['weeks'])
  start=max(0,previous['week']-1)
  if previous['week']:
   skip=len(previous['weeks'][-1]['events']);previous_ids={x['id'] for x in previous['weeks'][-1]['events']}
   assert all(a is b for a,b in zip(s['weeks'][start]['events'][:skip],previous['weeks'][-1]['events']))
  assert all(a is b for a,b in zip(s['weeks'][:start],previous['weeks'][:start]))
 # Full read-only audits compare each week's totals immediately rather than retaining
 # a Counter keyed by every player/week for the entire history. Recovery still
 # retains the full ledger so it can report and repair all differences.
 stream_weekly=previous is None and not repair_aggregates
 if stream_weekly:
  for i,p in ps.items():assert len(p['weekly'])==s['week'], 'Player aggregate mismatch: '+i+' / Invalid weekly length'
 for j,w in enumerate(s['weeks'][start:],start):
  if progress:progress(j+1,s['week'])
  assert w['week']==j+1, 'Week sequence mismatch'
  for e in w['events'][skip if j==start else 0:]:
   if previous is not None:
    assert e['id']==f"W{w['week']:04}-{e['region']}-{e['kind']}"
    assert j!=start or not previous['week'] or e['id'] not in previous_ids
   assert e['id'] not in eventids;eventids.add(e['id']);kind=e['kind'];r=e['region'];n={'solo':1,'duo':2,'trio':3,'squad':4}[e['format']];ent={tuple(t) for t in e['entrants']};seen=set();payout=0
   assert len(ent)==len(e['entrants']) and len({i for t in ent for i in t})==len(ent)*n
   for t in ent:
    for i in t:appear[i]+=1;assert i in ps
    if kind in ('major','reload') or (kind.startswith('division') and not e.get('division_rules')):assert all(ps[i]['home']==r for i in t)
   if kind=='major':
    validate_major(e)
   elif e['qualifier']:
    assert {tuple(x['players']) for x in e['qualifier']}==ent
    limit=e.get('qualifier_cap',{'reload':40,'practice':50,'performance':26,'division1':50}.get(kind,CAPS.get(kind,{}).get(r,len(ent))));assert {tuple(x['players']) for x in e['results']}=={tuple(x['players']) for x in e['qualifier'][:limit]}
   boosted=e.get('prize_boost_rules',0)==1
   if boosted:assert boost_active(s,w['week'],kind)
   assert e.get('prize_boost_rules',0) in (0,1)
   for rank,x in enumerate(e['results'],1):
    t=tuple(x['players']);assert t in ent and t not in seen and x['rank']==rank;seen.add(t)
    assert x['vr']==sum(m[2]==1 for m in x['matches']) and x['kills']==sum(m[3] for m in x['matches']) and x['points']==sum(m[4] for m in x['matches'])
    table=s['prize_each_tables'].get(kind,{}).get(r,[]);money=event_money(kind,x,[] if kind.startswith('division') and not e.get('division_rules') else table,boosted)
    assert x['prize_each']==money and x['team_prize']==n*money;payout+=n*money
    for i in t:
     tot[i]+=money;wt[i,w['week']]+=money;vr[i]+=x['vr'];wins[i]+=int(rank==1 and not kind.startswith('victory'));bykind[i][kind]+=money;byregion[i][r]+=money
     if r=='LAN':lan[i]+=money
     elif ps[i]['home']!=r:away[i]+=money
   assert payout==e['pool']
   for row in tactics.event_rows(e):tactics.check_row(row)
   if e.get('final100_rules'):
    assert e['final100_rules']==1 and final100_active(s,w['week'],kind)
    assert e['qualifier_cap']==FINAL_100[kind] and e['final_lobby_size']==FINAL_100[kind]
    assert len(e['results'])==min(len(ent),FINAL_100[kind]) and len(e['qualifier'])==len(ent)
    assert all(m[1]==1 for x in e['results'] for m in x['matches'])
   if kind in VICTORY_LOBBIES and e.get('victory_rules'):
    cap=VICTORY_LOBBIES[kind];limit=e['qualifier_cap'];assert e['victory_rules']==2 and isinstance(limit,int) and limit>=CAPS[kind][r] and limit%cap==0 and e['final_lobby_size']==cap
    assert len(e['results'])==min(limit,len(ent)) and all(len(x['matches'])==3 for x in e['results'])
    lobby_count=(len(e['results'])+cap-1)//cap;wins_by_lobby=Counter((m[0],m[1]) for x in e['results'] for m in x['matches'] if m[2]==1)
    assert len(wins_by_lobby)==3*lobby_count and all(v==1 for v in wins_by_lobby.values()) and payout==300*n*lobby_count
   if kind in MORE_CUPS:
    size,lobby,qgames,fgames,vrprize,weeks,day,mode=MORE_CUPS[kind]
    assert n==size and e['more_cup_rules']==1 and e['qualifier_cap']==MORE_CAPS[kind][r] and e['completed_offset']==day and scheduled(s,w['week'],kind,weeks)
    assert len(e['qualifier'])==len(ent) and len(e['results'])==min(MORE_CAPS[kind][r],len(ent))
    assert all(len(x['matches'])==qgames for x in e['qualifier']) and all(len(x['matches'])==fgames for x in e['results'])
    if boosted and kind=='victory_squad_br':vrprize=100
    if vrprize:
     lobby_count=math.ceil(len(e['results'])/lobby);winners=Counter((m[0],m[1]) for x in e['results'] for m in x['matches'] if m[2]==1)
     assert len(winners)==fgames*lobby_count and all(v==1 for v in winners.values()) and payout==size*vrprize*fgames*lobby_count
    else:assert payout==size*sum(event_prizes(kind,MORE_PRIZES[kind][r],boosted)[:len(e['results'])])
   if kind in PLATFORM_CUPS:
    size,lobby,q,f,vrprize,weeks,day,mode=PLATFORM_CUPS[kind]
    assert n==size and r in R and scheduled(s,w['week'],kind,weeks) and e['completed_offset']==day
    assert all(ps[i]['home']==r for t in ent for i in t)
    if q:
     assert e['qualifier_cap']==PLATFORM_CAPS[kind][r]
     assert len(e['qualifier'])==len(ent) and len(e['results'])==min(len(ent),e['qualifier_cap'])
     assert all(len(x['matches'])==q for x in e['qualifier'])
    else:assert not e['qualifier'] and seen==ent
    assert all(len(x['matches'])==f for x in e['results'])
   if kind in TEAM_CASH:
    size,limit,paid,schedule=TEAM_CASH[kind];assert n==size and e['qualifier_cap']==limit and e['completed_offset']==2 and e['team_cash_rules']==1
    assert scheduled(s,w['week'],kind,schedule) and len(e['results'])==min(limit,len(ent))
    assert len(e['qualifier'])==len(ent) and all(len(x['matches'])==10 for x in e['qualifier']) and all(len(x['matches'])==6 for x in e['results'])
    assert payout==size*sum(event_prizes(kind,TEAM_CASH_PRIZES[kind][r],boosted)[:len(e['results'])])
   if kind=='performance':assert len(e['results'])==(min(33,len(ent)) if e.get('final100_rules') else 26) and payout==4800 and sum(x['vr'] for x in e['results'])==4
   if kind.startswith('division') and e.get('division_rules'):dv.validate_event(e,ps)
   elif kind.startswith('division'):
    assert not e['qualifier'] and len(e['results'])==len(ent) and payout==0
    level=int(kind[-1]);assert all(x['division_before']==level and 1<=x['division_after']<=3 and abs(x['division_after']-level)<=1 for x in e['results'])
  if stream_weekly:
   for i,p in ps.items():assert p['weekly'][j]==wt[i,j+1], 'Player aggregate mismatch: '+i+' / Historical weekly mismatch: W'+str(j+1)
   wt.clear()
  # Drop the last decoded event before expanding the next archived week.
  e=None
 if progress:progress(s['week'],s['week'])
 for i,p in ps.items():
  assert p['duo_id'] is None or (ps[p['duo_id']]['duo_id']==i and ps[p['duo_id']]['home']==p['home']), 'Invalid duo: '+i
  expected=dict(total=tot[i],overseas=away[i],lan=lan[i],vr=vr[i],wins=wins[i],events_played=appear[i],by_event=dict(bykind[i]),by_region=dict(byregion[i]))
  if previous is None:
   if repair_aggregates:expected['weekly']=[wt[i,w] for w in range(1,s['week']+1)]
  else:
   assert len(p['weekly'])==s['week'], 'Invalid weekly length: '+i
   assert not prefix_weeks or p['weekly'][:prefix_weeks]==previous_players[i]['weekly'][:prefix_weeks], 'Historical weekly mismatch: '+i
   assert p['weekly'][prefix_weeks:]==[wt[i,w] for w in range(prefix_weeks+1,s['week']+1)], 'Recent weekly mismatch: '+i
  if repair_aggregates:
   old_total+=p['total'];old_appear+=p['events_played']
   bad=[k for k,v in expected.items() if p[k]!=v]
   if bad:
    changed_players+=1;differences.update(bad);p.update({k:expected[k] for k in bad})
  else:
   for k,v in expected.items():assert p[k]==v, 'Player aggregate mismatch: '+i+' / '+k+' (saved '+str(p[k])[:100]+', expected '+str(v)[:100]+')'
 out=dict(players=len(ps),weeks=s['week'],events=previous_events+len(eventids),total=sum(tot.values()),overseas=sum(away.values()),lan=sum(lan.values()),earners=sum(v>0 for v in tot.values()))
 if repair_aggregates:out['repair']=dict(changed_players=changed_players,fields=dict(differences),old_total=old_total,new_total=out['total'],old_appearances=old_appear,new_appearances=sum(appear.values()))
 return out

def main():
 p=argparse.ArgumentParser();p.add_argument('save',type=Path);p.add_argument('--weeks',type=int,default=0);p.add_argument('--out',type=Path);a=p.parse_args();assert a.weeks>=0;s=json.loads(a.save.read_text());validate(s);advance(s,a.weeks);print(validate(s));print([(x['name'],x['home'],x['total']) for x in sorted(s['players'],key=lambda x:-x['total'])[:10]]);
 if a.out:a.out.write_text(json.dumps(s,ensure_ascii=False,separators=(',',':')))
if __name__=='__main__':main()
