import json, copy
import service, engine, ai
from collections import Counter
from pathlib import Path

old=json.loads(Path('initial.json').read_text(encoding='utf-8'))
old_players=copy.deepcopy(old['players'])
v=service.load(old)
assert len(v['roster'])==5223 and v['total']==0 and v['calendar']['extra_start_week']==1
assert all(p['total']==0 for p in v['roster'])
assert len(v['calendar']['schedule'])==14
assert v['calendar']['victory_v14_start']==1
assert v['calendar']['qualifier_caps']['victory_br']['ASIA']==600
assert v['calendar']['qualifier_caps']['victory_reload']['EU']==480
assert v['calendar']['qualifier_caps']['victory_duo_reload']['EU']==240
assert sum(len(ws)*len(v['calendar']['pools'][k]) for k,ws in v['calendar']['schedule'].items())==431
assert all(service.state['players'][i]['id']==p['id'] for i,p in enumerate(old_players))
before={p['id']:dict(p['regional_divisions']) for p in service.state['players']}
v=service.advance(2)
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
assert v['eventCount']>=280
assert sum(map(sum,engine.dv.TEAM_PRIZES.values()))==108700
assert all(e['pool']==sum(engine.dv.TEAM_PRIZES[e['region']][:len(e['results'])]) for w in service.state['weeks'] for e in w['events'] if e['kind']=='division1')
assert any(p['regional_divisions'][r]<engine.dv.bottom(r) for p in service.state['players'] for r in engine.R if r!=p['home'])
print('DIVISION PASS',sum(e['pool'] for w in service.state['weeks'] for e in w['events'] if e['kind']=='division1'),sum(p['overseas'] for p in service.state['players']),sum(p['total']>0 for p in service.state['players']))
assert engine.validate(service.state)['total']==v['total']
ai.validate_careers(service.state)
assert v['earners']>1620 and v['victory_earners']>0
print('VICTORY EXPANDED',json.dumps({'earners':v['earners'],'vc_earners':v['victory_earners'],'vc_prize':sum(v['types'].get(k,0) for k in engine.VICTORY_LOBBIES),'total':v['total'],'events':v['eventCount'],'caps':v['calendar']['qualifier_caps']}))
print('FULL SEASON PASS',v['eventCount'],v['total'])
