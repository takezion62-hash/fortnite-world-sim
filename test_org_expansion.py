import service,ai,copy,json
from collections import Counter
v=service.initial()
assert len(v['orgs'])==112
assert Counter(o['region'] for o in v['orgs'].values())=={r:16 for r in ai.REGIONS}
assert len({o['name'].casefold() for o in v['orgs'].values()})==112
assert sum(o['capacity'] for o in v['orgs'].values())==896
assert all(o['source_url'] and o['simulated_affiliation'] for o in v['orgs'].values())
s=service.state
new={k for k,o in s['organizations'].items() if o.get('expansion')=='3.3'}
assert len(new)==70 and all(s['organizations'][k]['joined_week']==1 for k in new)
saved=service.dump();service.load(saved);assert service.dump()==saved
# Simulate a pre-expansion save and verify all old memberships and salaries survive loading.
legacy=json.loads(saved);legacy['org_expansion_v33_enabled']=False
legacy['organizations']={k:o for k,o in legacy['organizations'].items() if k not in new}
service.load(legacy)
service.advance_days(1)
old=json.loads(service.dump());old.pop('org_expansion_v33_enabled')
contracts={p['id']:(p['career']['org'],p['career']['salary'],p['career']['contract_until'],p['career']['salary_total'],copy.deepcopy(p['career']['org_history'])) for p in old['players']}
history=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending'])
v=service.load(old)
assert len(v['orgs'])==112 and service.state['weeks']==history and service.state['daily_pending']==pending
assert all((p['career']['org'],p['career']['salary'],p['career']['contract_until'],p['career']['salary_total'],p['career']['org_history'])==contracts[p['id']] for p in service.state['players'])
assert all(service.state['organizations'][k]['joined_week']==2 for k in new)
# Complete week then trigger recruiting on the next week.
service.advance_days(7)
assert any(p['career']['org'] in new for p in service.state['players'])
assert ai.validate_careers(service.state) is None
print('ORG EXPANSION PASS',len(v['orgs']),sum(p['career']['org'] in new for p in service.state['players']))
