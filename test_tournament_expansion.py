import json, copy
import service, engine, ai
from collections import Counter
from pathlib import Path

old=json.loads(Path('initial.json').read_text(encoding='utf-8'))
old_players=copy.deepcopy(old['players'])
v=service.load(old)
assert len(v['roster'])==3280 and v['total']==0 and v['calendar']['extra_start_week']==1
assert all(p['total']==0 for p in v['roster'])
assert len(v['calendar']['schedule'])==12
assert sum(len(ws)*len(v['calendar']['pools'][k]) for k,ws in v['calendar']['schedule'].items())==407
assert all(service.state['players'][i]['id']==p['id'] for i,p in enumerate(old_players))
v=service.advance(2)
events=service.state['weeks'][1]['events']
assert sum(e['kind']=='performance' for e in events)==7
assert all(len(e['results'])==26 and e['pool']==4800 for e in events if e['kind']=='performance')
assert all(x['prize_each']==400*x['vr'] for e in events if e['kind']=='performance' for x in e['results'])
assert any(x['division_after']!=x['division_before'] for e in events if e['kind'].startswith('division') for x in e['results'])
v=service.advance(1)
assert sum(e['kind']=='practice' for e in service.state['weeks'][2]['events'])==7
assert all(len(e['results'])==50 for e in service.state['weeks'][2]['events'] if e['kind']=='practice')
saved=service.dump();v=service.load(saved);assert service.dump()==saved
v=service.advance(9)
assert v['eventCount']==407
assert engine.validate(service.state)['total']==v['total']
ai.validate_careers(service.state)
print('FULL SEASON PASS',v['eventCount'],v['total'])
