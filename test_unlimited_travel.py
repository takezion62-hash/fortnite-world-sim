import random,json,copy
import daily_engine as d
import engine,service
ps={'a':{'travel_tendency':1},'b':{'travel_tendency':1}}
src={r:[] for r in engine.R};src['ASIA']=[('a','b')]
all_regions=d.assign(src,ps,random.Random(5))
assert all(all_regions[r]==[('a','b')] for r in engine.R)
old=d.assign(src,ps,random.Random(5),unlimited=False)
assert sum(bool(x) for x in old.values())==2
ps['a']['travel_tendency']=ps['b']['travel_tendency']=0
assert sum(bool(x) for x in d.assign(src,ps,random.Random(5)).values())==1
service.initial();v=service.advance_days(1)
assert v['travel']['multi_region_players']>0 and v['travel']['max_foreign_regions']>=2
assert v['calendar']['unlimited_travel_start_week']==1
# Verify a legacy midweek save continues its current week unchanged.
old=json.loads(service.dump());old.pop('unlimited_travel_start_week');old['rules'].pop('unlimited_travel_v18')
history=copy.deepcopy(old['weeks']);v=service.load(old);assert v['calendar']['unlimited_travel_start_week']==2
assert service.state['weeks']==history
save=service.dump();service.load(save);assert service.dump()==save
service.advance_days(7)
assert service.state['weeks'][0]['events'][:len(history[0]['events'])]==history[0]['events']
print('UNLIMITED TRAVEL: ALL SEVEN REGIONS POSSIBLE, LEGACY SAVE PRESERVED')
