import service,engine,copy,json
v=service.initial();service.advance_days(2)
original=json.loads(service.dump());broken=copy.deepcopy(original)
p=broken['players'][0];p['total']+=500;p['weekly'][-1]+=500;p['events_played']+=1
try:engine.validate(broken)
except AssertionError as e:assert 'Player aggregate mismatch' in str(e)
else:raise AssertionError('corrupted totals accepted')
# Raw backup is available even for invalid aggregates.
service.restore_begin(service.pack({k:v for k,v in broken.items() if k!='weeks'}))
for w in broken['weeks']:service.restore_week(service.pack(w))
assert json.loads(service.restore_raw())==broken
# Preview never changes live state, and reports every altered field.
preview=service.recover_candidate(copy.deepcopy(broken))
assert preview['report']['changed_players']==1
assert preview['report']['old_total']-preview['report']['new_total']==500
assert preview['report']['fields']=={'total':1,'events_played':1,'weekly':1}
assert json.loads(service.dump())==original
service.recover_candidate(copy.deepcopy(broken),True)
assert json.loads(service.dump())==original
# Structural corruption must not be repaired as an aggregate difference.
bad=copy.deepcopy(original);bad['weeks'][0]['events'][0]['results'][0]['team_prize']+=1
try:service.recover_candidate(bad)
except AssertionError:pass
else:raise AssertionError('invalid event was repaired')
print('RECOVERY BACKUP PREVIEW REBUILD STRUCTURAL REJECTION PASS')
