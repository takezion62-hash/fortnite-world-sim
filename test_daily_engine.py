import copy,json
import service,engine,daily_engine
from pathlib import Path
v=service.initial();assert v['current_date']=='2026-04-01' and v['total']==0
v=service.advance_days(1)
assert v['current_date']=='2026-04-02' and v['completed_week']==0 and v['day_offset']==1
assert {x['kind'] for x in v['events']}=={'victory_br'} and v['total']>0
v=service.advance_days(3)
assert v['current_date']=='2026-04-05'
assert any(x['kind']=='division1' and x['in_progress'] for x in v['events'] if 'in_progress' in x)
pending=[x for x in service.state['daily_pending'] if x['kind']=='division1']
assert pending and all(set(x['rounds'])=={'Day 1'} for x in pending)
assert not any(e['kind']=='division1' for e in service.state['weeks'][-1]['events'])
p=service.event(pending[0]['id']);assert p['in_progress'] and p['pool']==0 and '決勝' not in p['rounds']
save=service.dump();before=v['total'];v=service.load(save);assert service.dump()==save
v=service.advance_days(1)
assert v['current_date']=='2026-04-06' and v['total']==before
assert all(set(x['rounds'])=={'予選 累計'} for x in service.state['daily_pending'])
assert {'Day 1','Day 2','予選 累計'}==set(service.event(service.state['daily_pending'][0]['id'])['rounds'])
v=service.advance_days(1)
assert v['current_date']=='2026-04-07' and v['total']>before and not service.state['daily_pending']
v=service.advance_days(1);assert v['completed_week']==1 and v['current_date']=='2026-04-08'
a=service.dump();service.initial();service.advance(1);assert service.dump()==a
# Import an actual pre-daily progressed weekly save without replaying its events.
legacy=json.loads(Path('initial.json').read_text(encoding='utf-8'));service.load(legacy);engine.advance(service.state,1)
old=service.dump();old=json.loads(old);old.pop('day_offset');old.pop('daily_pending')
history=copy.deepcopy(old['weeks']);v=service.load(old);assert v['current_date']=='2026-04-08'
service.advance_days(1);assert service.state['weeks'][:1]==history
print('DAILY STAGES, PAYOUT TIMING, RELOAD, BATCH EQUIVALENCE AND LEGACY SAVE PASS')
