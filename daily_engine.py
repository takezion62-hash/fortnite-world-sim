"""Daily tournament engine. No future stage is simulated before its calendar day."""
import random, statistics
from collections import Counter
import engine as e
import ai
import division_v12 as dv
import editorial
import autonomous
import tactics
import format_teams
import career_mode

def prepare(s):
 s.setdefault('day_offset',0)
 s.setdefault('daily_pending',[])
 editorial.prepare(s)
 autonomous.prepare(s)
 format_teams.prepare(s)
 s.setdefault('prize_boost_start_week',s['week']+1)
 s['rules']['prize_boost_v40']={'first_week':s['prize_boost_start_week'],'cash_kinds':sorted(e.BOOST_CASH),'cash_multiplier':1.5,'rounding':'nearest whole USD, half up','squad_vr_each':100,'notes':'Game-only future prize increase; no retroactive payout changes.'}
 s.setdefault('final100_start_week',s['week']+1)
 s['rules']['final100_v38']={'first_week':s['final100_start_week'],'caps':e.FINAL_100,'notes':'Solo Cash 100; Performance 33 trios. Victory, Unreal, Reload, Mobile unchanged. Historical events and prize rules preserved.'}
 s.setdefault('tactics_start_week',s['week']+1)
 s['rules']['match_tactics']='Per-match strategy based on simulated style, abilities, energy, score gap and format; no changes to points/prizes; historical results unchanged'
 s.setdefault('team_cash_start_week',s['week']+1)
 s.setdefault('unlimited_travel_start_week',s['week']+1)
 s['rules']['away']='Open tournaments: independent decisions for each of six overseas regions, no foreign-region count cap; chronological fatigue; FNCS Major and Solo Reload remain home-locked; LAN separate'
 s['rules']['unlimited_travel_v18']={'first_week':s['unlimited_travel_start_week'],'probability':'per region, team mean travel tendency; Division minimum 0.15','pending':'already registered teams keep their existing entries'}
 s['rules']['division_v12']['overseas']='No foreign-region count cap in daily engine; independent regional qualification'
 s['rules']['entry_policy_v28']='Optional open tournaments use learned event preferences, energy, reservations and coordinated team choice; home Division and championship obligations retained; historical results unchanged; no foreign region cap'
 # Existing saves enter at the next complete season, avoiding retrospective qualification.
 s.setdefault('elite_start_week',1 if not s['week'] else ((s['week']-1)//12+1)*12+1)
 s.setdefault('elite_slots',[])
 s['prize_each_tables']['reload_elite']=e.ELITE_PRIZES
 s['prize_each_tables']['reload_world']={'LAN':e.ELITE_WORLD_PRIZES}
 s['rules']['elite_v30']={'first_week':s['elite_start_week'],'sources':e.ELITE_SOURCES,'format':'compressed Open and final; no separate heats prizes; LAN combined leaderboard proxy; home-region qualifiers; fictional dates'}
 s.setdefault('weekly_cups_start_week',s['week']+1)
 s['rules']['weekly_cups_v32']={'first_week':s['weekly_cups_start_week'],'kinds':sorted(e.WEEKLY_KINDS),'notes':'same session days and regional prize tables; championships unchanged; migration next week'}
 s.setdefault('platform_start_week',s['week']+1)
 s['rules']['platform_v31']={'sources':e.PLATFORM_SOURCES,'first_week':s['platform_start_week'],'notes':'fictional platform/rank and schedule; home-region entries; Mobile compressed open/final only; NA Console historic table reused in NAC/NAW; Championship Cup simulated format/prizes, not verified'}
 for kind,table in e.PLATFORM_PRIZES.items():s['prize_each_tables'][kind]=table
 s.setdefault('more_cups_start_week',s['week']+1)
 s['rules']['more_cups_v29']={'sources':e.CUP_SOURCES,'calendar':'fictional 12-week rotation, both rounds same day','eligibility':'open game roster; no ranked account gates modeled','scoring':'Duos BR VC historical points; other in-game-only scoring approximated; Zero Build uses adjusted existing abilities','first_week':s['more_cups_start_week']}
 for kind,table in e.MORE_PRIZES.items():s['prize_each_tables'][kind]=table
 for kind,table in e.TEAM_CASH_PRIZES.items():s['prize_each_tables'][kind]=table
 s['rules']['team_cash_v17']={'schedule':'Thu qualifier / Fri final; fictional rotation','prize':'half the existing solo per-player prize table, minimum $50, additional paid places use final tier','team_formation':'persistent duos; temporary trios and squads; no foreign-region count cap per cup','first_week':s['team_cash_start_week']}
 return s

def combine(a,b):
 """Merge two distinct match days and rerank by cumulative points."""
 lookup={tuple(x['players']):x for x in b}
 for x in a:
  y=lookup[tuple(x['players'])];offset=len(x['matches'])
  x['matches'] += [[m[0]+offset,*m[1:]] for m in y['matches']]
  if 'tactics' in x or 'tactics' in y:x['tactics']=x.get('tactics','B'*offset)+y.get('tactics','B'*len(y['matches']))
  for k in ('points','kills','vr','placement_sum'):x[k]+=y[k]
 a.sort(key=lambda x:(-x['points'],-x['vr'],-x['kills'],x['placement_sum'],x['players']))
 for i,x in enumerate(a,1):x['rank']=i
 return a

def rows_teams(rows):return [tuple(x['players']) for x in rows]
def assign(src,ps,rng,minimum=0,unlimited=True,autonomous_mode=False,picker=None,kind=None):
 if picker is not None:
  assigned={r:[] for r in e.R}
  for r in e.R:
   for t in src[r]:
    if picker(t,kind,r,minimum):assigned[r].append(t)
    for dest in e.ORDER:
     if dest!=r and picker(t,kind,dest,minimum):assigned[dest].append(t)
  return assigned
 assigned={r:list(src[r]) for r in e.R}
 for r in e.R:
  for t in src[r]:
   probability=max(0,min(1,max(minimum,statistics.mean(ps[i]['travel_tendency'] for i in t))))
   if unlimited:
    for dest in e.ORDER:
     if dest!=r:
      chance=statistics.mean(autonomous.travel_probability(ps[i],dest,minimum) for i in t) if autonomous_mode else probability
      if rng.random()<chance:assigned[dest].append(t)
   elif rng.random()<probability:
    assigned[rng.choice([x for x in e.R if x!=r])].append(t)
 return assigned

def cash_teams(kind,home,duos,ps,rng):
 size=e.TEAM_CASH[kind][0]
 if size==2:return {r:list(duos[r]) for r in e.R}
 result={}
 for r in e.R:
  # Keep regular duo partners together when possible; temporary lineups never change contracts or duo IDs.
  pairs=list(duos[r]);rng.shuffle(pairs)
  used={i for t in pairs for i in t}
  singles=[t[0] for t in home[r] if t[0] not in used];rng.shuffle(singles)
  teams=[]
  if size==4:
   while len(pairs)>=2:teams.append(pairs.pop()+pairs.pop())
   if pairs:singles.extend(pairs.pop())
  else:
   # Convert only enough pairs into single players to fill the third slots.
   while len(singles)<len(pairs) and pairs:singles.extend(pairs.pop())
   while pairs and singles:teams.append(pairs.pop()+(singles.pop(),))
   for t in pairs:singles.extend(t)
  rng.shuffle(singles)
  teams.extend(tuple(singles[i:i+size]) for i in range(0,len(singles)-size+1,size))
  assert len({i for t in teams for i in t})==size*len(teams)
  result[r]=teams
 return result

def validate(s):
 d=s.get('day_offset',0);p=s.get('daily_pending',[])
 assert isinstance(d,int) and 0<=d<=6 and isinstance(p,list)
 assert d or not p
 ids=set();valid_ids={x['id'] for x in s['players']}
 completed={x['id'] for x in s['weeks'][-1]['events']} if s['weeks'] else set()
 for x in p:
  assert x['id'] not in ids and x['id'] not in completed and x['id']==f"W{s['week']:04}-{x['region']}-{x['kind']}"
  ids.add(x['id'])
  assert 0<=x['last_offset']<d and x['kind'] in ('major','reload','world','practice','division1','division2','division3','division4','division5')+tuple(e.TEAM_CASH)
  assert x['entrants'] and all(i in valid_ids for t in x['entrants'] for i in t)
  assert x.get('rounds') and isinstance(x['rounds'],dict)
 format_teams.validate(s)
 career_mode.validate(s)
 return True

def advance(s,days,previous=None,archive_week=None):
 prepare(s)
 starting_week=s['week']
 ps={p['id']:p for p in s['players']}
 def eligible_home(w):
  out={r:[] for r in e.R}
  for p in ps.values():
   if career_mode.eligible(p,w):out[p['home']].append((p['id'],))
  return out
 duos=None
 # At a week boundary the pre-update home lists, caps and format context
 # would be discarded immediately. Build them only for the actual week.
 if s['day_offset']:
  home=eligible_home(s['week']);expanded_caps=e.victory_caps(s,week=s['week'])
  rosters,chemistry=format_teams.context(s,ps,s['week'])
 for _ in range(days):
  d=s['day_offset']
  if d==0:
   w=s['week']+1;sw=(w-1)%12+1;season=(w-1)//12+1
   if sw==1:s['world_slots']=[];s['elite_slots']=[]
   career_mode.defer_locked_retirements(s,w,ps)
   autonomous_mode=w>=s['autonomy_start_week']
   if autonomous_mode:autonomous.plan(s,w,ps)
   ai.tick(s,w,autonomous_mode=autonomous_mode);duos=None
   format_teams.update(s,w,ps);rosters,chemistry=format_teams.context(s,ps,w)
   # Old weekly data is immutable now; preserve the starting week's identity for incremental audit.
   if archive_week is not None and s['week']>starting_week and s['week']>=3:
    s['weeks'][-1]=archive_week(s['weeks'][-1])
   for p in ps.values():p['weekly'].append(0)
   s.update(week=w,season=season,week_in_season=sw)
   s['weeks'].append(dict(week=w,season=season,week_in_season=sw,events=[]))
   home=eligible_home(w);expanded_caps=e.victory_caps(s,week=w)
  w=s['week'];sw=s['week_in_season'];events=s['weeks'][-1]['events'];pending=s['daily_pending']
  news_before=editorial.snapshot(ps);news_start=len(events)
  rng=random.Random(s['seed']+104729*w+8000039*d)
  unlimited=w>=s['unlimited_travel_start_week'];autonomous_mode=w>=s['autonomy_start_week']
  tactical=w>=s['tactics_start_week']
  picker=autonomous.make_registration(s,w,d,ps) if autonomous_mode and unlimited and w>=s['entry_policy_start_week'] else None
  def sim(*args,slot=None,**kwargs):
   if slot in chemistry:kwargs['team_chemistry']=chemistry[slot]
   return e.simulate(*args,tactical=tactical,**kwargs)
  def source(kind,fallback):return rosters.get(format_teams.EVENT_SLOT.get(kind),fallback)
  def slot(kind):return format_teams.EVENT_SLOT.get(kind)
  def final_cap(kind,legacy):return e.final100_cap(s,w,kind,legacy)
  def final_meta(kind,meta):
   if e.final100_active(s,w,kind):meta.update(final100_rules=1,qualifier_cap=e.FINAL_100[kind],final_lobby_size=e.FINAL_100[kind])
   return meta
  def knock(*args,**kwargs):return e.knockout(*args,tactical=tactical,**kwargs)
  def prior(rows):return {tuple(x['players']):x for x in rows} if tactical else None
  if duos is None:
   duos={r:[] for r in e.R}
   for p in ps.values():
    if p['duo_id'] and p['id']<p['duo_id'] and career_mode.eligible(p,w) and career_mode.eligible(ps[p['duo_id']],w):duos[p['home']].append((p['id'],p['duo_id']))
  def record(kind,r,entrants,qual,fin,prizes=None,**meta):
   n=len(entrants[0]);paid=0;boosted=e.boost_active(s,w,kind)
   if boosted:meta['prize_boost_rules']=1
   for x in fin:
    money=e.event_money(kind,x,prizes or [],boosted);x['prize_each']=money;x['team_prize']=money*n;paid+=money*n
    for i in x['players']:
     p=ps[i];p['total']+=money;p['weekly'][-1]+=money;p['vr']+=x['vr'];p['wins']+=int(x['rank']==1 and not kind.startswith('victory'))
     p['by_event'][kind]=p['by_event'].get(kind,0)+money;p['by_region'][r]=p['by_region'].get(r,0)+money
     if r=='LAN':p['lan']+=money
     elif p['home']!=r:p['overseas']+=money
   for t in entrants:
    for i in t:ps[i]['events_played']+=1
   events.append(dict(id=f'W{w:04}-{r}-{kind}',kind=kind,region=r,format={1:'solo',2:'duo',3:'trio',4:'squad'}[n],entrants=[list(t) for t in entrants],qualifier=qual,results=fin,pool=paid,completed_offset=d,**meta))
  def start(kind,r,ts,rounds,**meta):
   x=dict(id=f'W{w:04}-{r}-{kind}',kind=kind,region=r,format={1:'solo',2:'duo',3:'trio',4:'squad'}[len(ts[0])],entrants=[list(t) for t in ts],rounds=rounds,last_offset=d,**meta)
   pending.append(x);return x
  def active(kind):return [x for x in pending if x['kind']==kind]
  def ts_of(x):return [tuple(t) for t in x['entrants']]
  def open_cup(kind):
   duo=kind=='victory_duo_reload';rel='reload' in kind;src=source(kind,duos) if duo else home;assigned=assign(src,ps,rng,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind=kind);fatigue=Counter()
   caps=expanded_caps if w>=s.get('victory_v14_start',10**12) else e.CAPS
   for r in e.ORDER:
    ts=assigned[r]
    if not ts:continue
    cap=20 if duo else 40 if rel else 100;table=e.RE if rel else e.BR
    limit=final_cap(kind,caps[kind][r]);q=sim(ts,ps,r,rng,10 if kind=='cash' else 8,cap,table,2,fatigue=fatigue,target=limit,slot=slot(kind))
    f=sim(rows_teams(q[:limit]),ps,r,rng,10 if kind=='cash' else 3,cap,table,3,mode='points' if kind=='cash' else 'vr',fatigue=fatigue,slot=slot(kind))
    meta=dict(victory_rules=2,qualifier_cap=limit,final_lobby_size=cap) if kind in e.VICTORY_LOBBIES and w>=s.get('victory_v14_start',10**12) else {}
    record(kind,r,ts,q,f,e.cash[r] if kind=='cash' else None,**final_meta(kind,meta))
    for t in ts:
     for i in t:fatigue[i]+=1
  for kind,offset in (('victory_br',0),('victory_reload',1),('victory_duo_reload',1),('cash',2)):
   if d==offset and e.scheduled(s,w,kind,s['rules']['calendar'][kind]):open_cup(kind)
  if w>=s['team_cash_start_week']:
   for kind,(size,limit,paid,schedule) in e.TEAM_CASH.items():
    if not e.scheduled(s,w,kind,schedule):continue
    # Independent random stream keeps the existing tournaments' random draws unchanged.
    crng=random.Random(s['seed']+1900019*w+8000039*d+size*997)
    if d==1:
     src=rosters.get(slot(kind));assigned=assign(src if src is not None else cash_teams(kind,home,duos,ps,crng),ps,crng,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind=kind);fatigue=Counter()
     for r in e.ORDER:
      ts=assigned[r]
      if not ts:continue
      q=sim(ts,ps,r,crng,10,limit,e.FN,2,fatigue=fatigue,target=limit,slot=slot(kind))
      start(kind,r,ts,{'予選':q},qualifier_cap=limit,team_cash_rules=1)
      for team in ts:
       for i in team:fatigue[i]+=1
    elif d==2:
     fatigue=Counter()
     for x in active(kind):
      r=x['region'];q=x['rounds']['予選'];f=sim(rows_teams(q[:limit]),ps,r,crng,6,limit,e.FN,4,fatigue=fatigue,slot=slot(kind))
      record(kind,r,ts_of(x),q,f,e.TEAM_CASH_PRIZES[kind][r],qualifier_cap=limit,team_cash_rules=1)
      pending.remove(x)
      for team in ts_of(x):
       for i in team:fatigue[i]+=1
  if sw in (4,8):
   if d==2:
    for r in e.R:
     ts=duos[r];q=sim(ts,ps,r,rng,11,50,e.FN,2)
     start('major',r,ts,{'Play-In Day 1':q})
   elif d==3:
    for x in active('major'):
     first=x['rounds'].pop('Play-In Day 1');q=combine(first,sim(ts_of(x),ps,x['region'],rng,11,50,e.FN,2,prior=prior(first)))
     x['rounds']['Play-In 累計']=q;x['last_offset']=d
   elif d==4:
    for x in active('major'):
     r=x['region'];q=x['rounds']['Play-In 累計'];big=r in ('EU','NAC');groups=3 if big else 2;slots=10 if big else 18
     heat_count=min(groups*50,max(groups*(5+slots+1),int(len(q)*.85)//groups*groups));seed=[[] for _ in range(groups)]
     for idx,row in enumerate(q[:heat_count]):
      k=idx%groups;g=k if (idx//groups)%2==0 else groups-1-k;seed[g].append(tuple(row['players']))
     heats=[];qualified=[]
     for idx,ts in enumerate(seed,1):
      res,vr=knock(ts,ps,r,rng,5,3,target=slots);points=[tuple(y['players']) for y in res if not y['vr']][:slots];qualified+=vr+points
      heats.append({'heat':idx,'results':res,'vr_qualified':[list(t) for t in vr],'points_qualified':[list(t) for t in points]})
      x['rounds']['Heat '+str(idx)]=res
     x.update(heats=heats,qualified=[list(t) for t in qualified],play_in_cutoff=heat_count,last_offset=d)
   elif d==5:
    for x in active('major'):
     r=x['region'];qualified=[tuple(t) for t in x['qualified']];qs=set(qualified);remaining=[t for t in ts_of(x) if t not in qs]
     lcq=sim(remaining,ps,r,rng,11,50,e.FN,1,target=50);lcl,vr=knock(rows_teams(lcq[:50]),ps,r,rng,5 if r in ('EU','NAC') else 4,0);qualified+=vr
     assert len(set(qualified))==50
     x['rounds'].update({'LCQ予選':lcq,'Last Chance':lcl,'決勝 Day 1':sim(qualified,ps,r,rng,6,50,e.FN,4)})
     x.update(lcl_qualified=[list(t) for t in vr],last_offset=d)
   elif d==6:
    for x in active('major'):
     r=x['region'];rd=x['rounds'];f=combine(rd['決勝 Day 1'],sim(rows_teams(rd['決勝 Day 1']),ps,r,rng,6,50,e.FN,4,prior=prior(rd['決勝 Day 1'])))
     stages=dict(heats=x['heats'],lcq=rd['LCQ予選'],lcl=rd['Last Chance'],lcl_qualified=x['lcl_qualified'],play_in_cutoff=x['play_in_cutoff'])
     record('major',r,ts_of(x),rd['Play-In 累計'],f,e.major[r],stages=stages)
     already={tuple(t) for t in s['world_slots']};s['world_slots'] += [row['players'] for row in f if tuple(row['players']) not in already][:e.QUOTAS[r]]
     pending.remove(x)
  if sw==10:
   if d==2:
    for r in e.R:start('reload',r,home[r],{'予選':sim(home[r],ps,r,rng,12,40,e.RE,2,target=40)})
   if d==3:
    for x in active('reload'):
     r=x['region'];q=x['rounds']['予選'];f=sim(rows_teams(q[:40]),ps,r,rng,10,40,e.RE,5)
     record('reload',r,ts_of(x),q,f,e.reload[r]);pending.remove(x)
  if sw==12:
   if d==4:
    assert len(s['world_slots'])==50;ts=[tuple(t) for t in s['world_slots']]
    start('world','LAN',ts,{'決勝 Day 1':sim(ts,ps,'LAN',rng,6,50,e.FN,4)})
   if d==5:
    for x in active('world'):
     f=combine(x['rounds']['決勝 Day 1'],sim(ts_of(x),ps,'LAN',rng,6,50,e.FN,4,prior=prior(x['rounds']['決勝 Day 1'])))
     record('world','LAN',ts_of(x),[],f,e.world);pending.remove(x)
  if w>=s.get('extra_start_week',10**12):
   if sw in e.DIV_WEEKS:
    relegation=dv.relegation_active(s,w)
    if d==3:
     assigned=assign(duos,ps,rng,.15,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind='division');fatigue=Counter()
     for r in e.ORDER:
      groups={level:[] for level in range(1,dv.bottom(r)+1)}
      for t in assigned[r]:groups[max(ps[i]['regional_divisions'][r] for i in t)].append(t)
      for level,ts in groups.items():
       if not ts:continue
       kp=2 if level==1 else 0 if level==dv.bottom(r) else 1
       start('division'+str(level),r,ts,{'Day 1':sim(ts,ps,r,rng,11,50,e.FN,kp,fatigue=fatigue,target=50 if level==1 else dv.PROMOTION.get(level,50))},level=level,division_rules=3 if relegation else 2)
       for t in ts:
        for i in t:fatigue[i]+=1
    if d==4:
     fatigue=Counter()
     division_pending=[y for y in pending if y['kind'].startswith('division')]
     held={x['region'] for x in division_pending if x['division_rules']==3}
     entered={r:set() for r in held}
     for x in division_pending:
      if x['region'] in entered:entered[x['region']].update(i for t in x['entrants'] for i in t)
      r=x['region'];level=x['level'];ts=ts_of(x);kp=2 if level==1 else 0 if level==dv.bottom(r) else 1
      first=x['rounds']['Day 1'];second=sim(ts,ps,r,rng,11,50,e.FN,kp,fatigue=fatigue,target=50 if level==1 else dv.PROMOTION.get(level,50))
      promote={tuple(y['players']) for rows in (first,second) for y in rows[:dv.PROMOTION.get(level,0)]}
      q=combine(first,second)
      movements=dv.apply_movements(q,ps,r,level,w,promote) if x['division_rules']==3 else None
      if level==1:
       x['rounds']={'予選 累計':q};x['last_offset']=d
       if movements is not None:x['division_movements']=movements
      else:
       for y in q if movements is None else ():
        new=level-1 if tuple(y['players']) in promote else level
        y.update(division_before=level,division_after=new)
        for i in y['players']:ps[i]['regional_divisions'][r]=min(ps[i]['regional_divisions'][r],new)
       record(x['kind'],r,ts,[],q,[],division_rules=x['division_rules'],division_movements=movements if movements is not None else {'promoted':len(promote),'relegated':0});pending.remove(x)
      for t in ts:
       for i in t:fatigue[i]+=1
     if held:dv.apply_absences(ps,w,entered,held,career_mode.eligible)
     for p in ps.values():p['division']=p['regional_divisions'][p['home']]
    if d==5:
     fatigue=Counter()
     for x in active('division1'):
      r=x['region'];q=x['rounds']['予選 累計'];finalists=rows_teams(q[:50]);f=sim(finalists,ps,r,rng,6,50,e.FN,4,fatigue=fatigue)
      meta={'division_rules':x['division_rules']}
      if x['division_rules']==3:
       by_team={tuple(row['players']):row for row in q[:50]}
       for row in f:
        row.update({k:by_team[tuple(row['players'])][k] for k in ('division_before','division_after','division_players')})
       meta['division_movements']=x['division_movements']
      record('division1',r,ts_of(x),q,f,dv.PRIZES[r],**meta);pending.remove(x)
      if unlimited:
       for team in finalists:
        for i in team:fatigue[i]+=1
   if sw in e.PRACTICE_WEEKS:
    if d==3:
     eligible={r:[t for t in duos[r] if all(ps[i]['regional_divisions'][r]==1 for i in t)] for r in e.R}
     assigned=assign(eligible,ps,rng,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind='practice');fatigue=Counter()
     for r in (e.ORDER if unlimited else e.R):
      ts=assigned[r]
      if ts:
       start('practice',r,ts,{'予選':sim(ts,ps,r,rng,8,50,e.FN,2,fatigue=fatigue,target=50)})
       if unlimited:
        for team in ts:
         for i in team:fatigue[i]+=1
    if d==4:
     fatigue=Counter()
     for x in active('practice'):
      r=x['region'];q=x['rounds']['予選'];finalists=rows_teams(q[:50]);f=sim(finalists,ps,r,rng,6,50,e.PRACTICE_PTS,4,fatigue=fatigue)
      record('practice',r,ts_of(x),q,f,e.practice[r]);pending.remove(x)
      if unlimited:
       for team in finalists:
        for i in team:fatigue[i]+=1
   if e.scheduled(s,w,'performance',e.PERF_WEEKS) and d==6:
    trios=rosters.get('br_trio')
    if trios is None:
     trios={}
     for r in e.R:
      ids=[t[0] for t in home[r]];ids.sort(key=lambda i:e.rating(ps[i])+rng.uniform(-18,18),reverse=True)
      trios[r]=[tuple(ids[i:i+3]) for i in range(0,len(ids)-2,3)]
    assigned=assign(trios,ps,rng,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind='performance');fatigue=Counter()
    for r in (e.ORDER if unlimited else e.R):
     ts=assigned[r]
     if not ts:continue
     limit=final_cap('performance',26);q=sim(ts,ps,r,rng,8,33,e.FN,2,fatigue=fatigue,target=limit,slot='br_trio');f=sim(rows_teams(q[:limit]),ps,r,rng,4,33,e.FN,0,mode='vr100',fatigue=fatigue,slot='br_trio')
     record('performance',r,ts,q,f,[],**final_meta('performance',{}))
     if unlimited:
      for team in ts:
       for i in team:fatigue[i]+=1
  if w>=s['more_cups_start_week']:
   for idx,(kind,(size,lobby,qgames,fgames,vrprize,weeks,day,mode)) in enumerate(e.MORE_CUPS.items()):
    if not e.scheduled(s,w,kind,weeks) or d!=day:continue
    # Independent RNG and existing team formation / AI entry policy.
    rr=random.Random(s['seed']+2900019*w+9973*idx)
    src=rosters.get(slot(kind))
    if src is None:src=duos if size==2 else cash_teams('cash_squads',home,duos,ps,rr)
    assigned=assign(src,ps,rr,unlimited=unlimited,autonomous_mode=autonomous_mode,picker=picker,kind=kind)
    fatigue=Counter();table=e.RE if mode=='ZB Reload' else e.FN
    for r in e.ORDER:
     ts=assigned[r]
     if not ts:continue
     limit=e.MORE_CAPS[kind][r];zb=mode.startswith('ZB')
     q=sim(ts,ps,r,rr,qgames,lobby,table,1 if kind=='victory_duo_br' else 2,fatigue=fatigue,target=limit,zero_build=zb,slot=slot(kind))
     f=sim(rows_teams(q[:limit]),ps,r,rr,fgames,lobby,table,4,mode='vr' if vrprize else 'points',fatigue=fatigue,zero_build=zb,slot=slot(kind))
     record(kind,r,ts,q,f,e.MORE_PRIZES.get(kind,{}).get(r,[]),more_cup_rules=1,qualifier_cap=limit,game_mode=mode,final_lobby_size=lobby)
     for team in ts:
      for i in team:fatigue[i]+=1
  if w>=s['elite_start_week']:
   if sw in e.ELITE_WEEKS and d==1:
    rr=random.Random(s['seed']+3000019*w)
    locked={i for t in s['elite_slots'] for i in t}
    for r in e.ORDER:
     ts=[t for t in source('reload_elite',duos)[r] if not any(i in locked for i in t) and (picker is None or picker(t,'reload_elite',r))]
     if not ts:continue
     q=sim(ts,ps,r,rr,12,20,e.RE,2,target=20,slot='reload_elite')
     f=sim(rows_teams(q[:20]),ps,r,rr,8,20,e.ELITE_FINAL_TABLE,3,slot='reload_elite')
     slots=[]
     for row in f:
      if len(slots)>=e.ELITE_QUOTAS[r]:break
      if any(i in locked for i in row['players']):continue
      slots.append(list(row['players']));locked.update(row['players'])
     s['elite_slots'].extend(slots)
     record('reload_elite',r,ts,q,f,e.ELITE_PRIZES[r],qualifier_cap=20,lan_qualified=slots,game_mode='Reload',final_lobby_size=20)
   if sw==12 and d==6 and s['elite_slots']:
    rr=random.Random(s['seed']+3000077*w)
    ts=[tuple(t) for t in s['elite_slots']]
    f=sim(ts,ps,'LAN',rr,12,20,e.ELITE_FINAL_TABLE,3,slot='reload_elite')
    record('reload_world','LAN',ts,[],f,e.ELITE_WORLD_PRIZES,game_mode='Reload',final_lobby_size=20)
  if w>=s['platform_start_week']:
   for idx,(kind,(size,lobby,qgames,fgames,vrprize,weeks,day,mode)) in enumerate(e.PLATFORM_CUPS.items()):
    if not e.scheduled(s,w,kind,weeks) or d!=day:continue
    rr=random.Random(s['seed']+3100019*w+9973*idx)
    src=home if size==1 else source(kind,duos)
    for r in e.ORDER:
     ts=[t for t in src[r] if all(ps[i]['home']==r and autonomous.platform_eligible(ps[i],kind) for i in t) and (picker is None or picker(t,kind,r))]
     if not ts:continue
     table=e.RE if mode=='Blitz ZB' else e.FN
     cap=e.PLATFORM_CAPS.get(kind,{}).get(r,len(ts))
     q=sim(ts,ps,r,rr,qgames,lobby,table,2,target=cap,zero_build='ZB' in mode,platform_specialty=kind in ('mobile_series','console_cash','console_victory'),slot=slot(kind)) if qgames else []
     finalists=rows_teams(q[:cap]) if qgames else ts
     f=sim(finalists,ps,r,rr,fgames,lobby,table,4,mode='vr' if vrprize else 'points',zero_build='ZB' in mode,platform_specialty=kind in ('mobile_series','console_cash','console_victory'),slot=slot(kind))
     record(kind,r,ts,q,f,e.PLATFORM_PRIZES.get(kind,{}).get(r,[]),qualifier_cap=cap,game_mode=mode,final_lobby_size=lobby,platform_rules=1)
  if tactical:tactics.learn(ps,events[news_start:])
  if autonomous_mode:autonomous.daily(s,w,d,ps,events[news_start:],pending)
  editorial.publish(s,w,d,ps,news_before,events[news_start:],pending)
  s['day_offset']=(d+1)%7
  if not s['day_offset']:assert not pending
 e.validate(s,previous=previous);ai.validate_careers(s);validate(s);autonomous.validate(s)
 return s
