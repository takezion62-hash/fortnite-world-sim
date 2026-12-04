"""Exact daily progression and preparation work comparison against 5.4.1."""
import json, subprocess, time, types
import service, daily_engine, autonomous, format_teams
BASE='50163537665cf1ce49b779f625bca7b279e74f37'
def old(name):
 m=types.ModuleType('old_'+name)
 exec(compile(subprocess.check_output(['git','show',BASE+':'+name+'.py'],text=True),name+'.py','exec'),m.__dict__)
 return m
previous=old('daily_engine');previous_ai=old('autonomous')
service.initial()
original=service.save_core()
new_advance=daily_engine.advance;new_pick=autonomous.make_registration;context=format_teams.context
def run(advance,pick):
 calls=[]
 def counted(s,ps,w):
  calls.append(w);return context(s,ps,w)
 try:
  daily_engine.advance=advance;autonomous.make_registration=pick;format_teams.context=counted
  start=time.perf_counter()
  service.advance_days_browser(1);service.advance_days_browser(1)
  elapsed=time.perf_counter()-start
  return service.save_core(),[service.save_week(i) for i in range(service.state['week'])],calls,elapsed
 finally:
  daily_engine.advance=new_advance;autonomous.make_registration=new_pick;format_teams.context=context
ref,old_weeks,old_calls,t0=run(previous.advance,previous_ai.make_registration)
service.discard_browser_state();service.restore_begin(original);service.restore_finish(browser=True)
actual,new_weeks,new_calls,t1=run(new_advance,new_pick)
assert ref==actual and old_weeks==new_weeks
assert old_calls==[0,1,1] and new_calls==[1,1],(old_calls,new_calls)
print('DAILY_PREPARATION_BENCHMARK',json.dumps(dict(players=len(service.state['players']),days=2,previous_context_calls=len(old_calls),optimized_context_calls=len(new_calls),previous_seconds=round(t0,4),optimized_seconds=round(t1,4),speedup=round(t0/t1,3))))
print('DAILY PREPARATION EXACT SAVE AND TOURNAMENT RESULTS PASS')
