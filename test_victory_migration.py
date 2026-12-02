import copy, json
import service, engine
from pathlib import Path
from unittest.mock import patch
# Keep the original v1.3 baseline cohort deterministic even when the live roster grows.
# New-cohort capacity, full-season simulation and actual old-save migration are tested separately.
original_expand=service.expand_roster
original_read=Path.read_text
def baseline_read(self,*args,**kwargs):
 raw=original_read(self,*args,**kwargs)
 if self.name=='roster_expansion_07.json':
  manifest=json.loads(raw)
  manifest['players']=manifest['players'][:4155]
  return json.dumps(manifest,ensure_ascii=False)
 return raw
def baseline_expand(s):
 with patch.object(Path,'read_text',baseline_read):
  return original_expand(s)
service.expand_roster=baseline_expand
def measure(s):
 return {'earners':sum(p['total']>0 for p in s['players']),'vc_earners':sum(any(p['by_event'].get(k,0)>0 for k in engine.VICTORY_LOBBIES) for p in s['players']),'vc_prize':sum(sum(p['by_event'].get(k,0) for k in engine.VICTORY_LOBBIES) for p in s['players']),'total':sum(p['total'] for p in s['players'])}
service.initial()
s=service.state
s['victory_v14_start']=10**12
engine.advance(s,1)
old_events=copy.deepcopy(s['weeks'][0]['events'])
old_totals={p['id']:p['total'] for p in s['players']}
assert all('victory_rules' not in e for e in old_events)
# Load an actual progressed v1.3-style save and verify no retroactive rule changes.
old=copy.deepcopy(s);old.pop('victory_v14_start');old['rules'].pop('victory_v14',None)
loaded=service.load(old)
assert loaded['calendar']['victory_v14_start']==2
assert service.state['weeks'][0]['events']==old_events
assert all(p['total']==old_totals[p['id']] for p in service.state['players'])
engine.advance(service.state,1)
assert all(e.get('victory_rules')==2 for e in service.state['weeks'][1]['events'] if e['kind'].startswith('victory'))
assert service.state['weeks'][0]['events']==old_events
del old,old_events,old_totals
print('VICTORY MIGRATION PASS')
engine.advance(s,11)
baseline=measure(s)
assert baseline['earners']==1620 and baseline['total']==7209686
print('VICTORY BASELINE',json.dumps(baseline))
