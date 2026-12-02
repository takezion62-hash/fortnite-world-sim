import service,engine,copy,json
v=service.initial()
assert v['calendar']['weekly_cups_start_week']==1
assert all(v['calendar']['schedule'][k]==list(range(1,13)) for k in engine.WEEKLY_KINDS)
assert v['calendar']['schedule']['reload_elite']==[2,4,6,8]
assert v['calendar']['schedule']['unreal_cup']==[11]
assert v['calendar']['schedule']['championship_cup']==[11]
assert v['calendar']['schedule']['world']==[12]
assert sum(len(ws)*len(v['calendar']['pools'][k]) for k,ws in v['calendar']['schedule'].items())==sum(len(ws)*len(v['calendar']['pools'][k]) for k,ws in v['calendar']['legacy_schedule'].items())+7*(6*3+8*3+9*4+9*3+8)
service.advance_days(7)
events=service.state['weeks'][0]['events']
assert engine.WEEKLY_KINDS<={e['kind'] for e in events}
assert len({e['id'] for e in events})==len(events)
assert engine.validate(service.state)['total']==sum(p['total'] for p in service.state['players'])
saved=service.dump();service.load(saved);assert service.dump()==saved
# Actual old-style calendar save; new frequency is introduced from the following week.
service.initial();service.state['weekly_cups_start_week']=10**12
service.advance_days(2)
old=json.loads(service.dump());old.pop('weekly_cups_start_week');old['rules'].pop('weekly_cups_v32')
history=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending'])
v=service.load(old);assert v['calendar']['weekly_cups_start_week']==2
assert service.state['weeks']==history and service.state['daily_pending']==pending
service.advance_days(12)
assert engine.WEEKLY_KINDS<={e['kind'] for e in service.state['weeks'][1]['events']}
assert engine.validate(service.state)['total']==sum(p['total'] for p in service.state['players'])
print('WEEKLY CUPS PASS')
