"""Full previous-version oracle: exact rows, RNG, saves and measured elapsed time."""
import random, time, json, subprocess, types, gc
import service, engine, daily_engine
BASE='ffef55e7c19339fafc1ccf9c1398789d4a30ae8d'
old=types.ModuleType('old_engine')
exec(compile(subprocess.check_output(['git','show',BASE+':engine.py'],text=True),'old_engine.py','exec'),old.__dict__)
# Both implementations must receive their own reload table identity.
old.RE=engine.RE;old.ELITE_FINAL_TABLE=engine.ELITE_FINAL_TABLE
service.initial();s=service.state
ps={p['id']:p for p in s['players']};ids=list(ps)
def compare(teams,region,seed,matches,cap,table,kp,**kw):
 a=random.Random(seed);b=random.Random(seed)
 start=time.perf_counter();ref=old.simulate(teams,ps,region,a,matches,cap,table,kp,**kw);before=time.perf_counter()-start
 start=time.perf_counter();actual=engine.simulate(teams,ps,region,b,matches,cap,table,kp,**kw);after=time.perf_counter()-start
 assert ref==actual and a.getstate()==b.getstate(),(len(teams),region,seed,kw)
 return before,after
for size in (1,2,3,4):
 teams=[tuple(sorted(ids[i:i+size])) for i in range(0,1200,size)]
 chemistry={t:55+i%40 for i,t in enumerate(teams)}
 prior={t:{'points':i%103,'vr':i%4} for i,t in enumerate(teams)}
 for mode in ('points','vr','vr100'):
  for tactical in (False,True):
   compare(teams,'ME',302+size,4,100//size,engine.FN,2,mode=mode,tactical=tactical,target=26,team_chemistry=chemistry)
 compare(teams,'LAN',33,5,40,engine.RE,2,tactical=True,target=20,prior=prior,vr_priority=True,zero_build=True,platform_specialty=True,fatigue={i:2 for i in ids[::2]})
 compare(teams,'OCE',81,3,40,engine.ELITE_FINAL_TABLE,0,tactical=True,vr_priority=True,team_chemistry=chemistry)
compare([], 'EU',8,3,50,engine.FN,2,tactical=True)
compare([(ids[0],)],'LAN',8,3,50,engine.FN,0,tactical=True,vr_priority=True)
for kp in (0,2):
 teams=[tuple(ids[i:i+2]) for i in range(0,100,2)]
 a=random.Random(12);b=random.Random(12)
 assert old.knockout(teams,ps,'EU',a,5,kp,tactical=True,target=20)==engine.knockout(teams,ps,'EU',b,5,kp,tactical=True,target=20)
 assert a.getstate()==b.getstate()
# Actual old/new whole-week results including tournament payouts, AI and all rows.
# Start at a midweek checkpoint with pending rounds and reload exactly the same save.
service.advance_days_browser(2)
base_core=service.save_core();base_chunks=[service.save_week(i) for i in range(service.state['week'])]
new_sim=engine.simulate
try:
 engine.simulate=old.simulate
 start=time.perf_counter();service.advance_days_browser(7);before=time.perf_counter()-start
 expected_core=service.save_core();expected_chunks=[service.save_week(i) for i in range(service.state['week'])]
finally:engine.simulate=new_sim
service.discard_browser_state();service.restore_begin(base_core)
for blob in base_chunks:service.restore_week(blob)
service.restore_finish(browser=True)
start=time.perf_counter();service.advance_days_browser(7);after=time.perf_counter()-start
assert service.unpack(service.save_core())==service.unpack(expected_core)
assert [service.save_week(i) for i in range(service.state['week'])]==expected_chunks
core=service.save_core();chunks=[service.save_week(i) for i in range(service.state['week'])]
view=service.summary(browser=True)
service.discard_browser_state();service.restore_begin(core)
for blob in chunks:service.restore_week(blob)
assert service.restore_finish(browser=True)==view
assert service.unpack(service.save_core())==service.unpack(core)
assert [service.save_week(i) for i in range(service.state['week'])]==chunks
print('MATCH_FULL_WEEK_BENCHMARK',json.dumps(dict(previous_seconds=round(before,4),optimized_seconds=round(after,4),speedup=round(before/after,3),players=len(service.state['players']))))
# Compare independent repeated rounds on the same current roster.
ps={p['id']:p for p in service.state['players']};ids=list(ps)
for size,mode in ((1,'points'),(1,'vr'),(2,'points'),(3,'points'),(4,'points')):
 teams=[tuple(ids[i:i+size]) for i in range(0,2400,size)]
 times=[compare(teams,'ASIA',100+i,10,100//size,engine.FN,2,mode=mode,tactical=True,target=min(600,len(teams))) for i in range(3)]
 before=sum(x[0] for x in times);after=sum(x[1] for x in times)
 print('MATCH_DENSE_BENCHMARK',json.dumps(dict(size=size,mode=mode,teams=len(teams),matches=30,previous_seconds=round(before,4),optimized_seconds=round(after,4),speedup=round(before/after,3))))
print('MATCH DENSE INDICES EXACT RNG SAVE AND FULL WEEK PASS')
