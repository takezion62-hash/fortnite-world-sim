import service,engine,daily_engine,copy,json,time
v=service.initial()
slim=service.browser_view(v)
assert set(slim['roster'][0])==set(service.BROWSER_PLAYER_FIELDS)
assert len(slim['roster'])==14000
assert all(all(p[k]==q[k] for k in service.BROWSER_PLAYER_FIELDS) for p,q in zip(v['roster'],slim['roster']))
assert len(json.dumps(slim,ensure_ascii=False))<len(json.dumps(v,ensure_ascii=False))
assert service.detail(v['roster'][0]['id'])['weekly']==[]
service.advance_days(8)
before=service.state
service._week_summary_cache.clear()
v=service.summary()
assert len(service._week_summary_cache)==1
cached=service._week_summary_cache[1]
assert service.summary()==v and service._week_summary_cache[1] is cached
# Transactional copy retains immutable past; validation agrees with full audit.
v=service.advance_days(1)
assert service.state['weeks'][0] is before['weeks'][0]
assert service._week_summary_cache[1] is cached
assert engine.validate(service.state,previous=before)==engine.validate(service.state)
# Historical per-week payout tampering must still fail incremental validation.
p=service.state['players'][0];p['weekly'][0]+=1
try:engine.validate(service.state,previous=before)
except AssertionError:pass
else:raise AssertionError('historical weekly corruption accepted')
finally:p['weekly'][0]-=1
# Profile history still equals chronological scan, capped to the latest 200.
pid=v['roster'][0]['id'];hist=[]
for w in service.state['weeks']:
 for ev in w['events']:
  row=next((x for x in ev['results'] if pid in x['players']),None)
  if row:hist.append(dict(week=w['week'],kind=ev['kind'],region=ev['region'],rank=row['rank'],prize=row['prize_each'],vr=row['vr'],kills=row['kills'],points=row['points']))
  elif any(pid in t for t in ev['entrants']):hist.append(dict(week=w['week'],kind=ev['kind'],region=ev['region'],rank=None,prize=0,vr=0,kills=0,points=0))
assert service.detail(pid)['history']==hist[-200:]
full=len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode())
small=len(json.dumps(service.browser_view(v),ensure_ascii=False,separators=(',',':')).encode())
print('BROWSER_PAYLOAD_BYTES',full,small,round(100*(1-small/full),2))
raw=service.dump()
core=service.save_core()
chunks=[service.save_week(i) for i in range(service.state['week'])]
service.restore_begin(core)
for c in chunks:service.restore_week(c)
service.restore_finish()
assert service.dump()==raw
assert service.summary()==v
print('V34 PERFORMANCE AND LOSSLESS SAVE PASS')
