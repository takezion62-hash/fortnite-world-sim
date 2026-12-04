"""Pinned previous engine oracle; timings exclude serialization and comparison."""
import json, subprocess, types, time, copy, gc
import service, ai, autonomous, format_teams, engine
BASE='f180e667b2fff165be4555c4a3a96b0d9fbc4661'
def previous(name):
 m=types.ModuleType('old_'+name)
 exec(compile(subprocess.check_output(['git','show',BASE+':'+name+'.py'],text=True),name+'.py','exec'),m.__dict__)
 return m
old_ai=previous('ai');old_auto=previous('autonomous');old_teams=previous('format_teams')
service.initial()
# Check exact rating arithmetic for every real-roster player.
assert all(ai.rating(p)==old_ai.rating(p) for p in service.state['players'])
# Exercise a fixed hardcore player, user-directed training and active retirement.
def create():
 return service.career_command('career_create',{'name':'Career benchmark','home':'ASIA','specialty':'fighter','platform':'PC','difficulty':'hardcore','ability_mode':'fixed'})['career_mode']
c=create()
service.career_command('career_plan',{'mode':'training','focus':'fighting','target':'ALL','region':'HOME'})
# Compare first-week formation (all format slots and mixed-region teams) and
# a later boundary with existing teams, prior results and active contracts.
base_core=service.save_core()
base_chunks=[]
targets=[(ai,'tick',old_ai.tick),(autonomous,'daily',old_auto.daily),(format_teams,'update',old_teams.update)]
new=[getattr(m,n) for m,n,_ in targets]
def timed(fn,label,times):
 def run(*args,**kwargs):
  start=time.perf_counter()
  try:return fn(*args,**kwargs)
  finally:times[label]=times.get(label,0.)+time.perf_counter()-start
 return run
def restore(core,chunks):
 service.discard_browser_state()
 service.restore_begin(core)
 for i,b in enumerate(chunks):service.restore_week(b,len(chunks)>=4 and i<len(chunks)-1)
 service.restore_finish(browser=True)
def run(use_old):
 times={}
 for (module,name,old),fn in zip(targets,new):
  setattr(module,name,timed(old if use_old else fn,module.__name__+'.'+name,times))
 start=time.perf_counter()
 try:
  service.advance_days_browser(7)
  elapsed=time.perf_counter()-start
 finally:
  for (module,name,_),fn in zip(targets,new):setattr(module,name,fn)
 return elapsed,times
def compare(core,chunks,label,old_first=True):
 order=(True,False) if old_first else (False,True)
 measurements={};expected_core=None;expected_chunks=None
 for i,use_old in enumerate(order):
  restore(core,chunks);gc.collect()
  measurements[use_old]=run(use_old)
  current_core=service.save_core();current_chunks=[service.save_week(j) for j in range(service.state['week'])]
  if i==0:expected_core=current_core;expected_chunks=current_chunks
  else:
   assert service.unpack(current_core)==service.unpack(expected_core),label
   assert current_chunks==expected_chunks,label
  del current_core,current_chunks
 before,bt=measurements[True];after,at=measurements[False]
 print('CAREER_WEEK_BENCHMARK',json.dumps(dict(scenario=label,previous_seconds=round(before,4),optimized_seconds=round(after,4),speedup=round(before/after,3),players=len(service.state['players']))))
 for name in sorted(bt):
  print('CAREER_COMPONENT_BENCHMARK',json.dumps(dict(scenario=label,component=name,previous_seconds=round(bt[name],4),optimized_seconds=round(at[name],4),speedup=round(bt[name]/at[name],3))))
 return expected_core,expected_chunks
core,chunks=compare(base_core,base_chunks,'initial_formation',True)
restore(core,chunks)
# At W1 completion the old player retires next week; new user joins next week.
service.career_command('career_delete',{'player_id':c['id']})
c2=create();assert c2['id']!=c['id']
service.career_command('career_plan',{'mode':'rest','focus':'rotation','target':'ALL','region':'HOME'})
base_core=service.save_core();base_chunks=[service.save_week(i) for i in range(service.state['week'])]
core,chunks=compare(base_core,base_chunks,'existing_teams_retirement',False)
restore(core,chunks)
p=next(p for p in service.state['players'] if p['id']==c['id'])
assert p['duo_id'] is None and p['career']['org'] is None
assert service.summary(browser=True)['career_mode']['id']==c2['id']
assert service.unpack(service.save_core())==service.unpack(core)
assert [service.save_week(i) for i in range(service.state['week'])]==chunks
engine.validate(service.state)
print('CAREER GROWTH MATCHING CONTRACTS RETIREMENT EXACT SAVE PASS')
