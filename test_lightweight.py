import service,engine,daily_engine,copy,json,time
v=service.initial()
service.advance_days(1)
prior=service.state
prior_event=prior['weeks'][0]['events'][0]
before=copy.deepcopy(prior_event)
expected=copy.deepcopy(prior);daily_engine.advance(expected,2)
v=service.advance_days(2)
assert service.state==expected
assert service.state['weeks'][0]['events'][0] is prior_event and prior_event==before
assert engine.validate(service.state)['total']==v['total']
raw=service.dump();core=service.save_core();chunks=[service.save_week(i) for i in range(service.state['week'])]
service.restore_begin(core)
for chunk in chunks:service.restore_week(chunk)
service.restore_finish();assert service.dump()==raw
print('LIGHTWEIGHT SAVE PASS',len(raw.encode()),len(core)+sum(map(len,chunks)))
# Benchmark two days after a full season with identical initial state and deterministic outcomes.
service.advance_days(81)
base=service.state
t=time.perf_counter();slow=copy.deepcopy(base);daily_engine.advance(slow,1);slow_time=time.perf_counter()-t
t=time.perf_counter();service.advance_days(1);fast_time=time.perf_counter()-t
assert slow==service.state
assert engine.validate(service.state)['total']==sum(p['total'] for p in service.state['players'])
print('LIGHTWEIGHT BENCHMARK',json.dumps({'old_seconds':round(slow_time,3),'new_seconds':round(fast_time,3),'weeks':service.state['week']}))
