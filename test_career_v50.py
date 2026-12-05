import service,career_mode as cm,engine,autonomous,copy,json
service.initial();assert service.summary(browser=True)['career_mode'] is None
service.advance_days(2);s=service.state
old_players=copy.deepcopy(s['players']);old_weeks=copy.deepcopy(s['weeks']);pending=copy.deepcopy(s['daily_pending'])
v=service.career_command('career_create',{'name':'Rose test','home':'ASIA','specialty':'fighter','platform':'PC'})
s=service.state
assert s['roster_size']==15401 and s['players'][:-1]==old_players and s['weeks']==old_weeks and s['daily_pending']==pending
p=s['players'][-1];assert p['id']==cm.PLAYER_ID and p['joined_week']==2 and p['total']==0 and p['division']==3
assert v['career_mode']['active'] is False and v['career_mode']['rating']<70
try:service.career_command('career_create',{'name':'second','home':'EU','specialty':'solo','platform':'PC'})
except ValueError:pass
else:raise AssertionError('second career was created')
plan={'mode':'training','focus':'fighting','target':'ALL','region':'HOME'}
service.career_command('career_plan',plan)
service.advance_days(5);p=service.state['players'][-1]
assert p['events_played']==0 and p['career']['autonomy']['days']==0
# Registration veto and regional preference; new game rule permits home Division absence.
assert cm.entry_decision(service.state,p,'cash','ASIA',.5,'opportunity')==(0.,'user_plan',True)
assert cm.entry_decision(service.state,p,'division','ASIA',1.,'division_priority')==(0.,'user_plan',True)
service.advance_days_browser(1);s=service.state;p=s['players'][-1];assert p['career']['autonomy']['history'][-1]['action']=='training'
assert p['career']['autonomy']['history'][-1]['focus']=='fighting' and p['career']['autonomy']['history'][-1]['gain']>0
assert all(cm.PLAYER_ID not in t for e in s['weeks'][-1]['events'] for t in e['entrants'])
service.career_command('career_plan',{'mode':'rest','focus':'fighting','target':'ALL','region':'HOME'})
service.advance_days_browser(1);p=service.state['players'][-1];assert p['career']['autonomy']['history'][-1]['action']=='rest'
service.career_command('career_plan',{'mode':'competition','focus':'fighting','target':'cash','region':'ASIA'})
p=service.state['players'][-1]
assert cm.entry_decision(service.state,p,'cash','ASIA',.1,'opportunity')==(1.,'user_plan',False)
assert cm.entry_decision(service.state,p,'cash','EU',.1,'opportunity')[2]
assert cm.entry_decision(service.state,p,'victory_br','ASIA',.1,'opportunity')[2]
service.advance_days_browser(1);s=service.state;p=s['players'][-1]
assert any(e['kind']=='cash' and e['region']=='ASIA' and any(cm.PLAYER_ID in t for t in e['entrants']) for e in s['weeks'][-1]['events'])
assert p['events_played']>0 and p['career']['autonomy']['history'][-1]['action']=='competition'
assert engine.validate(s)['total']==sum(p['total'] for p in s['players'])
v=service.summary(browser=True);assert v['career_mode']['total']==p['total'] and v['career_mode']['events_played']==p['events_played']
assert set(v['roster'][-1])==set(service.BROWSER_PLAYER_FIELDS)
raw=service.dump();service.load(raw);assert service.dump()==raw
core=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
service.restore_begin(core)
for blob in chunks:service.restore_week(blob)
assert service.restore_finish(browser=True)==v
assert service.dump()==raw
print('CAREER CREATE MIGRATION TRAIN REST COMPETE SAVE RESTORE PASS')
