import service,engine,json,gc
# Compare one request against the exact week-aligned checkpoint sequence.
# Start midweek to include existing pending qualifiers. Test actual full roster.
service.initial();service.advance_days_browser(2)
base_core=service.save_core();base_weeks=[service.save_week(i) for i in range(service.state['week'])]
service.advance_days_browser(15)
expected_core=service.save_core();expected_weeks=[service.save_week(i) for i in range(service.state['week'])]
expected_summary=service.summary(browser=True)
service.discard_browser_state()
service.restore_begin(base_core)
for blob in base_weeks:service.restore_week(blob)
service.restore_finish(browser=True)
for n in (5,7,3):
 service.advance_days_browser(n)
 assert engine.validate(service.state)['total']==service.save_info()['total']
 # Simulate a successful persisted checkpoint: reload every completed batch.
 core=service.save_core();chunks=[service.save_week(i) for i in range(service.state['week'])]
 service.discard_browser_state()
 service.restore_begin(core)
 for i,blob in enumerate(chunks):service.restore_week(blob,len(chunks)>=4 and i<len(chunks)-1)
 service.restore_finish(browser=True)
assert service.unpack(service.save_core())==service.unpack(expected_core)
assert [service.save_week(i) for i in range(service.state['week'])]==expected_weeks
assert service.summary(browser=True)==expected_summary
# Count actual historical decompressions on a real archived week. The list
# must be built once, not once for pool and again for compact result rows.
service.advance_days_browser(5)
assert service.state['week']==4
service._week_summary_cache.clear()
calls={}
original=service.ArchivedWeek.materialize
def counted(self):
 calls[self['week']]=calls.get(self['week'],0)+1
 return original(self)
service.ArchivedWeek.materialize=counted
try:
 v=service.summary(browser=True)
 assert calls and all(n==1 for n in calls.values()),calls
 service.summary(browser=True)
 assert all(n==1 for n in calls.values()),calls
finally:service.ArchivedWeek.materialize=original
print('CHECKPOINT FULL ROSTER EXACT RESULTS SAVE RESTORE AND SINGLE DECODE PASS')
