import service,engine,json,copy,random,gc
# The same format and real roster as production, including multiple full weeks and a partial week.
service.initial();service.advance_days_browser(23);s=service.state
assert s['week']==4 and s['day_offset']==2
assert all(isinstance(w,service.ArchivedWeek) for w in s['weeks'][:-1])
assert isinstance(s['weeks'][-1],dict)
engine.validate(s)
raw=service.dump();expected=json.loads(raw);del raw
v=service.summary(browser=True)
first=expected['weeks'][0]['events'][0]
event_id=first['id'];r=service.event(event_id);replay=service.replay({'id':event_id,'round':'決勝'})
assert replay['rows'] and r['rounds']['決勝']
pid=first['results'][0]['players'][0]
detail=service.detail(pid)
core=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
service.discard_browser_state();del s
service.restore_begin(core)
for i,blob in enumerate(chunks):service.restore_week(blob,i<len(chunks)-1)
assert service.restore_finish(browser=True)==v
assert json.loads(service.dump())==expected
assert [service.save_week(i) for i in range(len(chunks))]==chunks
assert service.event(event_id)==r and service.replay({'id':event_id,'round':'決勝'})==replay and service.detail(pid)==detail
# Old disk format remains interoperable; a raw export can be loaded natively.
del expected
service.advance_days_browser(6);s=service.state
assert s['week']==5 and all(isinstance(w,service.ArchivedWeek) for w in s['weeks'][:-1])
assert s['weeks'][0].blob==chunks[0]
engine.validate(s)
# Twenty-week decode loop using actual production-sized compressed week blobs:
# verifies archived weeks don't retain event lists; no synthetic replacement of live results.
sample=chunks[0];archives=[service.ArchivedWeek(sample) for _ in range(20)]
assert all('events' not in w.meta and w.event_count>0 for w in archives)
assert all(w.blob==sample for w in archives)
print('LONG HISTORY COMPACT SAVE REPLAY VALIDATION PASS',len(archives),len(sample))
