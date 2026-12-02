import copy,json,service,autonomous,daily_engine,engine
service.initial()
p=copy.deepcopy(service.state['players'][0]);a=p['career']['autonomy']
kind='victory_br'
a['goal']='first_prize';a['energy']=100
base=autonomous.registration_score(p,kind,p['home'],0)[0]
assert base>autonomous.registration_score(p,kind,p['home'],3)[0]
assert base>autonomous.registration_score(p,kind,p['home'],0,True)[0]
a['energy']=20
assert base>autonomous.registration_score(p,kind,p['home'],0)[0]
assert autonomous.registration_score(p,'division',p['home'],8)[0]==1
a['energy']=100
for _ in range(12):autonomous.observe_family(a,kind,.95,100)
assert autonomous.preference(p,kind)>autonomous.preference(p,'victory_reload')
# Actual registrations, not only descriptive scores.
v=service.advance_days(3)
ps=service.state['players']
assert sum(p['career']['autonomy']['entry_policy']['skipped_home'] for p in ps)>0
assert sum(p['career']['autonomy']['entry_policy']['entered_away'] for p in ps)>0
assert any(p['career']['autonomy']['entry_policy']['families'] for p in ps)
for event in service.state['weeks'][0]['events']:
 assert len({i for t in event['entrants'] for i in t})==sum(map(len,event['entrants']))
saved=service.dump();service.load(saved);assert service.dump()==saved
# Existing v2.7 midweek state: migration must not change earlier results or pending registrations.
service.initial();service.advance_days(2);old=json.loads(service.dump())
old.pop('entry_policy_start_week');old['rules'].pop('entry_policy_v28')
for p in old['players']:p['career']['autonomy'].pop('entry_policy')
history=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending'])
v=service.load(old);assert v['calendar']['entry_policy_start_week']==2
assert service.state['weeks']==history and service.state['daily_pending']==pending
service.advance_days(5)
assert all(p['career']['autonomy']['entry_policy']['entered_home']==0 for p in service.state['players'])
service.advance_days(1)
assert sum(p['career']['autonomy']['entry_policy']['entered_home'] for p in service.state['players'])>0
assert engine.validate(service.state)['total']==sum(p['total'] for p in service.state['players'])
print('ENTRY POLICY PASS: learned preferences, rest, reservations, team choice, save migration')
