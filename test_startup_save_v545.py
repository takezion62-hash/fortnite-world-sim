"""Exact load/migration and gzip bytes compared against v5.4.4."""
import copy, json, subprocess, time, types
import service, engine, division_v12
BASE='7cf0dfc4ead29dfde520fef0b7da516591bbe2ff'
def old(name):
 m=types.ModuleType('old_'+name)
 exec(compile(subprocess.check_output(['git','show',BASE+':'+name+'.py'],text=True),name+'.py','exec'),m.__dict__)
 return m
old_s=old('service');old_e=old('engine');old_d=old('division_v12')
service.initial()
s=service.state
def compare(source):
 a=copy.deepcopy(source);b=copy.deepcopy(source)
 start=time.perf_counter();old_e.prepare_extra(a);old_d.prepare(a,engine.rating);before=time.perf_counter()-start
 start=time.perf_counter();engine.prepare_extra(b);division_v12.prepare(b,engine.rating);after=time.perf_counter()-start
 assert a==b
 return before,after
before,after=compare(s)
# Existing, partially migrated and fully legacy regional division states.
subset=copy.deepcopy(s)
for p in subset['players'][::97]:p.pop('division',None);p.pop('regional_divisions',None)
compare(subset)
for p in subset['players']:p.pop('regional_divisions',None)
compare(subset)
del subset
a=copy.deepcopy(s);b=copy.deepcopy(s)
old_s.expand_roster(a);service.expand_roster(b);assert a==b
# Check the missing-ID path, too: fresh seed exercises all name de-duplication.
with open('initial.json',encoding='utf-8') as f:a=json.load(f)
b=copy.deepcopy(a);old_s.expand_roster(a);service.expand_roster(b);assert a==b
del a,b
service.advance_days_browser(2)
state=service.state
def compare_pack(value):
 start=time.perf_counter();a=old_s.pack(value);before=time.perf_counter()-start
 start=time.perf_counter();b=service.pack(value);after=time.perf_counter()-start
 assert a==b and service.unpack(b)==old_s.unpack(a)
 return before,after,len(b)
for level in (1,3):
 service.SAVE_GZIP_LEVEL=old_s.SAVE_GZIP_LEVEL=level
 core=compare_pack({k:v for k,v in state.items() if k!='weeks'})
 week=compare_pack(state['weeks'][0])
 print('SAVE_ENCODING_BENCHMARK',json.dumps(dict(level=level,core_before=core[0],core_after=core[1],week_before=week[0],week_after=week[1],core_bytes=core[2],week_bytes=week[2])))
print('STARTUP_DIVISION_BENCHMARK',json.dumps(dict(players=len(state['players']),previous_seconds=before,optimized_seconds=after)))
print('STARTUP AND SAVE EXACT COMPATIBILITY PASS')
