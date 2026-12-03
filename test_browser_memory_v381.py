import service,engine,copy,json,random,gzip,base64,tracemalloc
# Streaming compression is byte-for-byte equivalent to the old JSON representation.
sample={'players':[{'id':str(i),'name':'選手🦊','weekly':[0,1,2]} for i in range(135)],'daily_pending':[{'entrants':[['p1']],'rounds':{'予選':[{'players':['p1'],'matches':[[1,1,1,2,3]]} for _ in range(129)]}}],'empty':[],'text':'あいう'}
assert gzip.decompress(base64.b64decode(service.pack(sample)))==json.dumps(sample,ensure_ascii=False,separators=(',',':')).encode('utf-8')
service.initial();service.advance_days(2);raw=service.dump()
# Compare both engines on a day with pending qualifiers and across a new week.
service.advance_days(6);expected=service.dump();expected_summary=service.browser_view(service.summary())
service.load(raw);service.advance_days_browser(6)
assert service.dump()==expected
assert service.summary(browser=True)==expected_summary
assert engine.validate(service.state)['total']==expected_summary['total']
# Streaming core and week roundtrip, including persistent format teams.
core=service.save_core();chunks=[service.save_week(i) for i in range(service.state['week'])]
service.restore_begin(core)
for blob in chunks:service.restore_week(blob)
assert service.restore_finish(browser=True)==expected_summary
assert service.dump()==expected
# Fail closed on a partially mutated state. The worker must not save that state.
original=service.daily_engine.advance
def fail(s,n,previous=None,archive_week=None):
 assert archive_week is service.archive_week
 s['players'][0]['total']+=1
 raise RuntimeError('simulated interrupted advance')
service.daily_engine.advance=fail
try:
 try:service.advance_days_browser(1)
 except RuntimeError:pass
 else:raise AssertionError('failure not propagated')
 assert service.state is None
finally:service.daily_engine.advance=original
print('BROWSER LOSSLESS ADVANCE STREAMING SAVE AND FAIL CLOSED PASS')
