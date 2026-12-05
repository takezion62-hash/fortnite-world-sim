"""Full startup audit retains exact checks while streaming weekly aggregates."""
import service,engine,copy
service.initial()
service.advance_days_browser(9)
s=service.state
core=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
baseline=engine.validate(s)
updates=[]
assert engine.validate(s,progress=lambda i,n:updates.append((i,n)))==baseline
assert updates[:s['week']]==[(i,s['week']) for i in range(1,s['week']+1)]
p=s['players'][0];p['weekly'][0]+=1
try:
 engine.validate(s)
except AssertionError as e:assert 'weekly mismatch' in str(e)
else:raise AssertionError('corrupt weekly total accepted')
report=engine.validate(s,repair_aggregates=True)
assert report['repair']['fields']['weekly']==1
assert service.save_core()==core
service.discard_browser_state()
service.restore_begin(core)
for i,b in enumerate(chunks):service.restore_week(b,i<len(chunks)-1)
messages=[]
v=service.restore_finish(browser='paged',progress=messages.append)
assert v['paged'] and v['week']==len(chunks)
for stage in ('1/2','2/2'):
 assert all(any(stage in m and 'W'+str(i)+' /' in m for m in messages) for i in range(1,len(chunks)+1)),messages
assert service.save_core()==core and [service.save_week(i) for i in range(len(chunks))]==chunks
# 120 archived weeks with no events, deliberately exercise the full-length
# historical ledger without simulating an expensive 120-week world.
service.initial();s=service.state
s['week']=120;s['weeks']=[service.archive_week({'week':i,'events':[]}) for i in range(1,121)]
for p in s['players']:p['weekly']=[0]*120
seen=[];assert engine.validate(s,progress=lambda i,n:seen.append((i,n)))['weeks']==120
assert seen[0]==(1,120) and seen[-1]==(120,120)
s['players'][0]['weekly'][99]=1
try:engine.validate(s)
except AssertionError as e:assert 'W100' in str(e)
else:raise AssertionError('historical corruption accepted')
print('STARTUP AUDIT PROGRESS STREAMING 120 WEEK LEDGER CORRUPTION AND SAVE ROUNDTRIP PASS')
