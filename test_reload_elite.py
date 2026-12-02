import copy,json,service,engine,autonomous
v=service.initial()
assert v['calendar']['elite_start_week']==1
assert sum(engine.ELITE_QUOTAS.values())==10
assert engine.ELITE_PRIZES['ASIA'][0]==1500
assert engine.ELITE_PRIZES['EU'][0]==15000
assert len(engine.ELITE_WORLD_PRIZES)==40
p=service.state['players'][0]
assert autonomous.elite_choice(p,100000,500)>autonomous.elite_choice(p,1000,500)
assert autonomous.elite_choice(p,100000,500,True)==0
service.advance_days(2)
old=json.loads(service.dump());old.pop('elite_start_week');old.pop('elite_slots');old['rules'].pop('elite_v30')
history=copy.deepcopy(old['weeks']);v=service.load(old)
assert v['calendar']['elite_start_week']==13 and service.state['weeks']==history
saved=service.dump();service.load(saved);assert service.dump()==saved
print('RES tables, opportunity scoring and legacy migration PASS')
