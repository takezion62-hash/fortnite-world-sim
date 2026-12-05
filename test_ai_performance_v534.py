"""Exact previous-version comparison; no altered scoring or RNG draws."""
import copy, json, subprocess, time, types, random
import service, autonomous, tactics, daily_engine, engine
BASE='a7a0c73a43e5572cb7cd86debfac23fceba8a86b'
def previous(name):
 module=types.ModuleType('old_'+name)
 source=subprocess.check_output(['git','show',BASE+':'+name+'.py'],text=True)
 exec(compile(source,name+'.py','exec'),module.__dict__)
 return module
old=previous('autonomous');old_tactics=previous('tactics')
service.initial()
s=service.state;s['division_relegation_start_week']=10**12
import division_v12;division_v12.prepare_relegation(s)
ps={p['id']:p for p in s['players']}
# Profile comparison includes all real-roster solos and representative teams.
ids=list(ps)
for i in ids:assert tactics.profile((i,),ps)==old_tactics.profile((i,),ps)
for size in (2,3,4):
 for i in range(0,1200,size):
  t=tuple(ids[i:i+size]);assert tactics.profile(t,ps)==old_tactics.profile(t,ps)
# Platform utility/pool cache must preserve choices for every scheduled day.
for w,d in ((1,0),(1,1),(11,0),(12,2)):
 assert autonomous.platform_choices(s,w,d,ps)==old.platform_choices(s,w,d,ps)
# All regions, representative solo and team registrations, changing loads,
# switching event kinds, and all mutation fields. Compare full player state.
def measure(module):
 copy_ps=copy.deepcopy(ps);world=dict(s,players=list(copy_ps.values()))
 start=time.perf_counter();pick=module.make_registration(world,1,2,copy_ps)
 decisions=[]
 for kind,size in [('cash',1),('cash_duos',2),('cash_trios',3),('cash',1)]:
  for i in range(0,6000,size):
   team=tuple(ids[i:i+size])
   for r in engine.ORDER:decisions.append(pick(team,kind,r))
 elapsed=time.perf_counter()-start
 return decisions,copy_ps,elapsed
ref,old_ps,t0=measure(old);actual,new_ps,t1=measure(autonomous)
assert actual==ref and new_ps==old_ps
print('AI_REGISTRATION_BENCHMARK',json.dumps({'previous_seconds':round(t0,4),'optimized_seconds':round(t1,4),'speedup':round(t0/t1,3),'team_region_decisions':len(ref)}))
del ref,actual,old_ps,new_ps
# Compare complete simulation across multiple days, not just isolated formulas.
# Use same original roster, versioned rules, random seed and all match results.
original_core=service.save_core()
new_pick=autonomous.make_registration;new_profile=tactics.profile
try:
 autonomous.make_registration=old.make_registration;tactics.profile=old_tactics.profile
 start=time.perf_counter();service.advance_days_browser(7);before=time.perf_counter()-start
 old_core=service.save_core();old_weeks=[service.save_week(i) for i in range(service.state['week'])]
finally:
 autonomous.make_registration=new_pick;tactics.profile=new_profile
service.discard_browser_state();service.restore_begin(original_core);service.restore_finish(browser=True)
start=time.perf_counter();service.advance_days_browser(7);after=time.perf_counter()-start
assert service.unpack(service.save_core())==service.unpack(old_core)
assert [service.save_week(i) for i in range(service.state['week'])]==old_weeks
print('AI_FULL_WEEK_BENCHMARK',json.dumps({'previous_seconds':round(before,4),'optimized_seconds':round(after,4),'speedup':round(before/after,3),'players':len(service.state['players'])}))
print('AI REGISTRATION PLATFORM PROFILE FULL WEEK EXACT PASS')
