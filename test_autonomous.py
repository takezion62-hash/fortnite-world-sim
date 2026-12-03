import service,autonomous,copy,json
v=service.initial();p=service.state['players'][0];a=p['career']['autonomy'];assert a['days']==0
p['travel_tendency']=.3;good=copy.deepcopy(p);bad=copy.deepcopy(p)
good['career']['autonomy']['regions']['EU']={'score':.9,'paid':3};bad['career']['autonomy']['regions']['EU']={'score':.1,'paid':0}
assert autonomous.travel_probability(good,'EU')>autonomous.travel_probability(bad,'EU')
rest=copy.deepcopy(good);rest['career']['autonomy']['energy']=10
assert autonomous.travel_probability(rest,'EU')<autonomous.travel_probability(good,'EU')
# Isolated daily policy must train when free and recover when exhausted.
p=copy.deepcopy(p);p['career']['autonomy']['energy']=30;ps={p['id']:p}
autonomous.daily({},1,0,ps,[],[])
assert p['career']['autonomy']['history'][-1]['action']=='rest'
p['career']['autonomy']['energy']=100;old=p['abilities'].copy()
autonomous.daily({},1,1,ps,[],[])
assert p['career']['autonomy']['history'][-1]['action']=='training'
assert sum(p['abilities'].values())>=sum(old.values())
service.initial();v=service.advance_days(7)
assert sum(v['autonomy_actions'].values())==15400
assert all(p['career']['autonomy']['days']==7 for p in service.state['players'])
assert any(p['career']['autonomy']['regions'] for p in service.state['players'])
saved=service.dump();service.load(saved);assert service.dump()==saved
# Previous-version saves initialize AI without retroactive participation or money changes.
old=json.loads(saved);old.pop('autonomy_start_week')
for p in old['players']:p['career'].pop('autonomy')
history=copy.deepcopy(old['weeks']);total=sum(p['total'] for p in old['players'])
v=service.load(old);assert v['calendar']['autonomy_start_week']==2 and v['total']==total
assert service.state['weeks']==history
service.advance_days(1)
assert all(p['career']['autonomy']['days']==1 for p in service.state['players'])
print('AUTONOMY: ADAPTIVE REGION CHOICE, REST, TRAINING, DAILY MEMORY, LEGACY SAVE PASS')
