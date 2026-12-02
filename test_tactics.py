import service,engine,tactics,random,copy,json
p=('balanced',.5,100,0)
assert tactics.choose(p,'vr',3,0,3,0,None)=='V'
assert tactics.choose(p,'points',4,4,6,100,60)=='P'
assert tactics.choose(p,'points',4,4,6,30,60)=='A'
assert tactics.choose(('aggressive',.8,100,0),'points',4,0,6,0,None)=='A'
assert tactics.choose(('patient',.2,100,0),'points',4,0,6,0,None)=='P'
service.initial();v=service.advance_days(1)
ev=service.state['weeks'][0]['events'][0]
assert all(set(x['tactics'])=={'V'} and len(x['tactics'])==3 for x in ev['results'])
assert all(len(x['tactics'])==len(x['matches']) for x in ev['qualifier'])
assert sum(v['match_tactics'].values())>0
assert service.event(ev['id'])['rounds']['決勝'][0]['tactics']==ev['results'][0]['tactics']
saved=service.dump();service.load(saved);assert service.dump()==saved
# Prior save migration preserves results, starts new tactics next week.
old=json.loads(saved);old.pop('tactics_start_week')
for p in old['players']:p['career'].pop('match_tactics',None)
history=copy.deepcopy(old['weeks'])
v=service.load(old);assert v['calendar']['tactics_start_week']==2
assert service.state['weeks']==history
service.advance_days(7);assert service.state['weeks'][0]['events'][:len(history[0]['events'])]==history[0]['events']
assert engine.validate(service.state)['total']==sum(p['total'] for p in service.state['players'])
print('TACTICS POLICY, VR FORMAT, MATCH RECORDS, MIGRATION PASS')
