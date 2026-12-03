import service,career_mode as cm,engine,copy,json
service.initial();s=service.state
expected={'easy':(78,86,80),'normal':(62,70,64),'hard':(50,58,52),'expert':(40,48,42),'hardcore':(30,38,32)}
assert cm.difficulty_options()=={k:{'base':b,'best':v,'balanced':z} for k,(b,v,z) in expected.items()}
assert service.summary(browser=True)['career_difficulties']==cm.difficulty_options()
args={'name':'Difficulty test Rose','home':'ASIA','specialty':'fighter','platform':'PC'}
# Test all creation choices without duplicating entire worlds.
for level,(base,best,balanced) in expected.items():
 for specialty in cm.SPECIALTIES:
  candidate=dict(s,players=list(s['players']))
  p=cm.create(candidate,dict(args,specialty=specialty,difficulty=level))
  assert p['abilities']==({k:balanced for k in cm.SKILLS} if specialty=='balanced' else {k:best if k==cm.FOCUS[specialty] else base for k in cm.SKILLS})
  assert candidate['career_mode']['difficulty']==level
  assert p['potential']==97 and p['division']==3 and p['total']==0
  assert candidate['players'][:-1]==s['players']
  assert cm.ability_floor(p)==(20 if level=='hardcore' else 40)
  assert cm.ability_floor(s['players'][0])==40
  cm.validate(candidate)
for invalid in ('unknown',None,[],42):
 candidate=dict(s,players=list(s['players']))
 try:cm.create(candidate,dict(args,difficulty=invalid))
 except ValueError:pass
 else:raise AssertionError('invalid difficulty accepted')
 assert len(candidate['players'])==len(s['players']) and 'career_mode' not in candidate
# Existing v5.0-5.2 career without a difficulty remains unchanged.
candidate=dict(s,players=list(s['players']))
p=cm.create(candidate,args)
assert p['abilities']['fighting']==70 and cm.difficulty(candidate)=='normal'
candidate['career_mode'].pop('difficulty')
prior=copy.deepcopy(p)
service.load(candidate)
assert service.state['players'][-1]==prior and 'difficulty' not in service.state['career_mode']
assert service.summary(browser=True)['career_mode']['difficulty']=='normal'
raw=service.dump();service.load(raw);assert service.dump()==raw
# Actual hardcore career progression, including weekly AI and browser-save restoration.
service.initial()
service.career_command('career_create',dict(args,difficulty='hardcore'))
service.career_command('career_plan',{'mode':'training','focus':'fighting','target':'ALL','region':'HOME'})
service.advance_days_browser(1);p=service.state['players'][-1]
assert p['abilities']['fighting']>38 and p['abilities']['fighting']<40,p['abilities']
assert all(29<=p['abilities'][k]<32 for k in cm.SKILLS if k!='fighting'),p['abilities']
assert p['career']['autonomy']['history'][-1]['action']=='training'
service.advance_days_browser(7);s=service.state;p=s['players'][-1]
assert all(20<=v<40 for k,v in p['abilities'].items() if k!='fighting')
assert p['career']['rating_history'][0]<35 and p['career']['rating_history'][-1]<38
assert all(min(q['abilities'].values())>=40 for q in s['players'] if q['id']!=cm.PLAYER_ID)
assert engine.validate(s)['total']==sum(q['total'] for q in s['players'])
v=service.summary(browser=True);assert v['career_mode']['difficulty']=='hardcore'
raw=service.dump();core=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
service.restore_begin(core)
for blob in chunks:service.restore_week(blob)
restored=service.restore_finish(browser=True)
assert restored==v, ('Browser summary mismatch after restore', [k for k in v if restored.get(k)!=v[k]])
# Chunk restore appends the weeks key after core keys; JSON object key order is
# not semantic. Compare every field, including all match rows and player histories.
before=json.loads(raw);after=json.loads(service.dump())
assert before==after, ('Save content mismatch after restore', [k for k in set(before)|set(after) if before.get(k)!=after.get(k)])
assert service.save_core()==core
assert all(service.save_week(i)==blob for i,blob in enumerate(chunks))
print('FIVE DIFFICULTIES LEGACY NORMAL HARDCORE GROWTH BROWSER SAVE PASS',p['abilities'])
