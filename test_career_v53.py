import service,career_mode as cm,engine,random,copy
for difficulty,(base,best) in cm.DIFFICULTIES.items():
 assert cm.initial_abilities(difficulty,'fighter','fixed')['fighting']==best
 assert all(v==base for k,v in cm.initial_abilities(difficulty,'fighter','fixed').items() if k!='fighting')
 assert set(cm.initial_abilities(difficulty,'balanced','fixed').values())=={base+2}
 for seed in range(10):
  fixed=cm.initial_abilities(difficulty,'fighter','fixed')
  roll=cm.initial_abilities(difficulty,'fighter','random',random.Random(seed))
  assert all(abs(roll[k]-fixed[k])<=5 for k in cm.SKILLS)
assert cm.initial_abilities('hardcore','fighter','random',random.Random(1))!=cm.initial_abilities('hardcore','fighter','fixed')
service.initial();s=service.state
def create(name='Rose',difficulty='hardcore',mode='fixed'):
 return service.career_command('career_create',{'name':name,'home':'ASIA','specialty':'fighter','platform':'PC','difficulty':difficulty,'ability_mode':mode})['career_mode']
def delete(c):service.career_command('career_delete',{'player_id':c['id']})
c=create();assert c['abilities']['fighting']==38 and c['abilities']['rotation']==30
delete(c);assert not service.state.get('career_mode') and len(service.state['players'])==15400
c=create();assert c['id']!='USER-001';pid=c['id']
service.career_command('career_plan',{'mode':'training','focus':'fighting','target':'ALL','region':'HOME'})
service.advance_days_browser(1);s=service.state;p=next(p for p in s['players'] if p['id']==pid)
assert p['abilities']['rotation']<32 and p['abilities']['fighting']<40,p['abilities']
assert p['career']['autonomy']['history'][-1]['action']=='training'
service.career_command('career_plan',{'mode':'competition','focus':'fighting','target':'cash','region':'ASIA'})
service.advance_days_browser(2);s=service.state
p=next(p for p in s['players'] if p['id']==pid);assert p['events_played']>0
history=copy.deepcopy(s['weeks']);pending=copy.deepcopy(s['daily_pending'])
delete(c);assert not s.get('career_mode') and s['weeks']==history and s['daily_pending']==pending
assert p['retire_week']==2
c2=create(mode='random');assert c2['id']!=pid and c2['total']==0 and c2['ability_mode']=='random'
service.advance_days_browser(4);s=service.state
p=next(p for p in s['players'] if p['id']==pid);past=(p['total'],p['events_played'],dict(p['abilities']))
service.advance_days_browser(1);s=service.state
assert not any(pid in t for e in s['weeks'][-1]['events']+s['daily_pending'] for t in e['entrants'])
assert not any(pid in rec[0] for records in s['format_teams'].values() for rec in records)
p=next(p for p in s['players'] if p['id']==pid);assert (p['total'],p['events_played'],p['abilities'])==past and p['duo_id'] is None and p['career']['org'] is None
assert service.detail(pid)['retired']
assert service.summary(browser=True)['career_mode']['id']==c2['id']
assert engine.validate(s)['total']==sum(p['total'] for p in s['players'])
raw=service.dump();service.load(raw);assert service.dump()==raw
# A player with an earned qualification is deferred; historical slot is not revoked.
p=copy.deepcopy(next(p for p in service.state['players'] if p['id']==pid))
fake={'world_slots':[[pid,'other']],'elite_slots':[]};cm.defer_locked_retirements(fake,2,{pid:p,'other':{}})
assert p['retire_week']==13
# Legacy v5.0 configs without difficulty remain normal; no reroll.
s=service.state;c=s['career_mode'];c.pop('difficulty');c.pop('ability_mode');before=copy.deepcopy(next(p for p in s['players'] if p['id']==c['player_id'])['abilities'])
service.load(service.dump());v=service.summary(browser=True)['career_mode']
assert v['difficulty']=='normal' and v['abilities']==before
print('DIFFICULTY RANDOM HARDCORE FLOOR RETIREMENT AND SAVE PASS')
