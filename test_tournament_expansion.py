import json, copy
import service, engine, ai
from collections import Counter
from pathlib import Path

old=json.loads(Path('initial.json').read_text(encoding='utf-8'))
old_players=copy.deepcopy(old['players'])
v=service.load(old)
assert len(v['roster'])==15400 and v['total']==0 and v['calendar']['extra_start_week']==1
assert all(p['total']==0 for p in v['roster'])
assert len(v['calendar']['schedule'])==28
assert v['calendar']['team_cash_start_week']==1
assert v['calendar']['unlimited_travel_start_week']==1
assert v['calendar']['autonomy_start_week']==1
assert v['calendar']['tactics_start_week']==1
assert v['current_date']=='2026-04-01' and v['calendar']['epoch']=='2026-04-01'
assert service.week_date(5)=='2026-04-29' and service.week_date(5,6)=='2026-05-05'
assert service.event_dates(1,'division1',1)[-1]['date']=='2026-04-06'
assert service.event_dates(1,'division1',2)==[{'date':'2026-04-04','stage':'順位決定戦'}]
assert v['calendar']['victory_v14_start']==1
# Independent capacity oracle for each region, using the published percentage rules.
import math
home_counts=Counter(p['home'] for p in v['roster'])
for kind,lobby,percent,team_size in [('victory_br',100,0.65,1),('victory_reload',40,0.60,1),('victory_duo_reload',20,0.60,2)]:
 for r in engine.R:
  expected=max(engine.CAPS[kind][r], math.ceil((home_counts[r]//team_size)*percent/lobby)*lobby)
  assert v['calendar']['qualifier_caps'][kind][r]==expected,(kind,r,expected)
  assert v['calendar']['pools'][kind][r]==300*team_size*(expected//lobby)
print('VICTORY CAPACITY PASS',json.dumps({k:v['calendar']['qualifier_caps'][k] for k in engine.VICTORY_LOBBIES}))
assert sum(len(ws)*len(v['calendar']['pools'][k]) for k,ws in v['calendar']['schedule'].items())==705
assert all(service.state['players'][i]['id']==p['id'] for i,p in enumerate(old_players))
before={p['id']:dict(p['regional_divisions']) for p in service.state['players']}
v=service.advance(2)
assert v['current_date']=='2026-04-15' and v['weeks'][0]['start_date']=='2026-04-01'
assert all(e['sessions'] for e in v['events'])
assert all(service.event(e['id'])['sessions']==e['sessions'] for e in v['events'][:3])
assert all(p['regional_divisions'][r]<=before[p['id']][r] for p in service.state['players'] for r in engine.R)
events=service.state['weeks'][1]['events']
assert sum(e['kind']=='performance' for e in events)==7
assert all(len(e['results'])==26 and e['pool']==4800 for e in events if e['kind']=='performance')
assert all(x['prize_each']==400*x['vr'] for e in events if e['kind']=='performance' for x in e['results'])
assert any(x['division_after']!=x['division_before'] for e in events if e['kind'].startswith('division') and e['kind']!='division1' for x in e['results'])
v=service.advance(1)
assert sum(e['kind']=='practice' for e in service.state['weeks'][2]['events'])==7
assert all(len(e['results'])==min(50,len(e['entrants'])) for e in service.state['weeks'][2]['events'] if e['kind']=='practice')
saved=service.dump();v=service.load(saved);assert service.dump()==saved
v=service.advance(9)
assert v['eventCount']>=448
assert sum(x['kind'] in engine.MORE_CUPS for w in service.state['weeks'] for x in w['events'])==84
team_events=[x for w in service.state['weeks'] for x in w['events'] if x['kind'] in engine.TEAM_CASH]
assert len(team_events)==84 and all(sum(x['kind']==kind for x in team_events)==28 for kind in engine.TEAM_CASH)
assert v['team_cash_earners']>0
print('TEAM CASH PASS',json.dumps({'events':len(team_events),'prize':sum(x['pool'] for x in team_events),'earners':v['team_cash_earners'],'all_earners':v['earners'],'by_kind':{k:sum(x['pool'] for x in team_events if x['kind']==k) for k in engine.TEAM_CASH}}))
assert sum(map(sum,engine.dv.TEAM_PRIZES.values()))==108700
assert all(e['pool']==sum(engine.dv.TEAM_PRIZES[e['region']][:len(e['results'])]) for w in service.state['weeks'] for e in w['events'] if e['kind']=='division1')
assert any(p['regional_divisions'][r]<engine.dv.bottom(r) for p in service.state['players'] for r in engine.R if r!=p['home'])
print('DIVISION PASS',sum(e['pool'] for w in service.state['weeks'] for e in w['events'] if e['kind']=='division1'),sum(p['overseas'] for p in service.state['players']),sum(p['total']>0 for p in service.state['players']))
assert engine.validate(service.state)['total']==v['total']
ai.validate_careers(service.state)
assert v['earners']>1620 and v['victory_earners']>0
elite=[x for w in service.state['weeks'] for x in w['events'] if x['kind']=='reload_elite']
assert len(elite)==28
lan=next(x for x in service.state['weeks'][-1]['events'] if x['kind']=='reload_world')
assert len(lan['entrants'])==40 and len({i for t in lan['entrants'] for i in t})==80
assert {tuple(t) for ev in elite for t in ev['lan_qualified']}=={tuple(t) for t in lan['entrants']}
assert lan['pool']==2*sum(engine.ELITE_WORLD_PRIZES)
for week in service.state['weeks']:
 for reg in engine.R:
  res=next((x for x in week['events'] if x['kind']=='reload_elite' and x['region']==reg),None)
  vc=next((x for x in week['events'] if x['kind']=='victory_duo_reload' and x['region']==reg),None)
  if res and vc:assert not ({i for t in res['entrants'] for i in t}&{i for t in vc['entrants'] for i in t})
platform=[x for w in service.state['weeks'] for x in w['events'] if x['kind'] in engine.PLATFORM_CUPS]
assert {x['kind'] for x in platform}==set(engine.PLATFORM_CUPS)
for ev in platform:
 assert ev['pool']==sum(x['team_prize'] for x in ev['results'])
 if ev['kind']=='unreal_cup':assert not ev['qualifier'] and all(len(x['matches'])==10 for x in ev['results'])
 if ev['kind']=='console_victory':assert all(x['prize_each']==100*x['vr'] for x in ev['results'])
assert v['completed_week']==12 and v['day_offset']==0 and not service.state['daily_pending']
import autonomous
assert autonomous.validate(service.state)
assert all(p['career']['autonomy']['days']==84 for p in service.state['players'])
assert len(v['autonomy_goals'])>=3
assert sum(v['autonomy_actions'].values())==15400
assert set(v['match_tactics'])==set('APBV')
print('TACTICS SEASON',json.dumps(v['match_tactics']))
print('AUTONOMY SEASON',json.dumps({'goals':v['autonomy_goals'],'actions':v['autonomy_actions'],'learned':sum(bool(p['career']['autonomy']['regions']) for p in service.state['players'])}))
homes={p['id']:p['home'] for p in service.state['players']}
from collections import defaultdict
travel=defaultdict(set)
for week in service.state['weeks']:
 for event in week['events']:
  if event['region']=='LAN' or event['kind'] in ('major','reload'):continue
  kind='division' if event['kind'].startswith('division') else event['kind']
  for team in event['entrants']:
   for i in team:
    if homes[i]!=event['region']:travel[(week['week'],kind,i)].add(event['region'])
assert max(map(len,travel.values()))>=3
print('UNLIMITED TRAVEL SEASON',json.dumps({'multi_region_players':len({i for (w,k,i),rs in travel.items() if len(rs)>=2}),'max_foreign_regions':max(map(len,travel.values())),'overseas_prize':v['overseas'],'earners':v['earners']}))
print('VICTORY EXPANDED',json.dumps({'earners':v['earners'],'vc_earners':v['victory_earners'],'vc_prize':sum(v['types'].get(k,0) for k in engine.VICTORY_LOBBIES),'total':v['total'],'events':v['eventCount'],'caps':v['calendar']['qualifier_caps']}))
assert v['current_date']=='2026-06-24'
assert v['last_completed_date']=='2026-06-23'
print('DATE CALENDAR PASS',v['current_date'],v['last_completed_date'])
print('FULL SEASON PASS',v['eventCount'],v['total'])
