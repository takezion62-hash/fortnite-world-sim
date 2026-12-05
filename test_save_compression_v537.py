"""Compare lossless gzip + base64 saves against the exact previous release."""
import base64, gzip, gc, hashlib, json, subprocess, time, types
import service
BASE='f783b29af199938e702cfcfb56dbb287a90b8b43'
old=types.ModuleType('old_service')
exec(compile(subprocess.check_output(['git','show',BASE+':service.py'],text=True),'old_service.py','exec'),old.__dict__)
def elapsed(fn,*args):
 start=time.perf_counter();value=fn(*args);return value,time.perf_counter()-start
# Real full-roster 23-day save with completed weeks and pending rounds.
service.initial();service.advance_days_browser(23)
s=service.state;assert s['week']==4
core={k:v for k,v in s.items() if k!='weeks'}
old_blobs=[];new_blobs=[];old_time=new_time=0.;repack_time=0.;repack_sizes=[];original_sizes=[]
def compare(value,label):
 global old_time,new_time,repack_time
 # Alternate execution order to reduce consistent first/second-run bias.
 if len(old_blobs)%2:
  b,t1=elapsed(service.pack,value);a,t0=elapsed(old.pack,value)
 else:
  a,t0=elapsed(old.pack,value);b,t1=elapsed(service.pack,value)
 assert service.unpack(a)==value and old.unpack(b)==value,label
 assert gzip.decompress(base64.b64decode(a))==gzip.decompress(base64.b64decode(b)),label
 repacked,tr=elapsed(service.repack_blob,a)
 if repacked:
  assert len(repacked)<len(a)
  assert gzip.decompress(base64.b64decode(repacked))==gzip.decompress(base64.b64decode(a)),label
  assert old.unpack(repacked)==value
  assert service.repack_blob(repacked)==''
 assert service.repack_blob(b)==''
 old_blobs.append(a);new_blobs.append(b);old_time+=t0;new_time+=t1
 if label!='core':repack_time+=tr;original_sizes.append(len(a));repack_sizes.append(len(repacked or a))
 print('SAVE_CHUNK_BENCHMARK',json.dumps(dict(chunk=label,previous_bytes=len(a),optimized_bytes=len(b),previous_seconds=round(t0,4),optimized_seconds=round(t1,4))))
compare(core,'core');del core
for i,w in enumerate(s['weeks']):
 value=w.materialize() if isinstance(w,service.ArchivedWeek) else w
 compare(value,'W'+str(i+1))
 del value
del w,s
expected=service.summary(browser=True)
# A versioned UI field was introduced in v5.5.0. The pinned service predates
# it, so compare its exact historical schema, not the new UI's extra key.
# All common fields (including payouts, roster, calendar and events) must
# still match; the new field is independently checked against the save.
saved_core=service.unpack(new_blobs[0])
assert expected['calendar']['division_relegation_start_week']==saved_core['division_relegation_start_week']
expected_old=dict(expected,calendar=dict(expected['calendar']))
del expected_old['calendar']['division_relegation_start_week']
del saved_core
def check_old_state():
 assert old.unpack(old.save_core())==service.unpack(new_blobs[0])
 for i,blob in enumerate(new_blobs[1:]):
  assert old.unpack(old.save_week(i))==service.unpack(blob)
eid=expected['events'][0]['id'];replay=service.replay({'id':eid,'round':'決勝'});event=service.event(eid)
service.discard_browser_state();gc.collect()
def restore(module,blobs):
 module.restore_begin(blobs[0])
 for i,b in enumerate(blobs[1:]):module.restore_week(b,i<len(blobs)-2)
 return module.restore_finish(browser=True)
def clear(module):
 module.discard_browser_state();gc.collect()
old_view,t0=elapsed(restore,old,old_blobs);assert old_view==expected_old;check_old_state();clear(old)
new_view,t1=elapsed(restore,service,new_blobs);assert new_view==expected
assert service.event(eid)==event and service.replay({'id':eid,'round':'決勝'})==replay
# Verify exact persisted logical state after restoration and continuation from both formats.
assert service.unpack(service.save_core())==service.unpack(new_blobs[0])
for i,b in enumerate(new_blobs[1:]):assert service.unpack(service.save_week(i))==service.unpack(b)
service.advance_days_browser(2)
continued_core=service.save_core();continued_weeks=[service.save_week(i) for i in range(service.state['week'])]
clear(service)
assert restore(service,old_blobs)==expected
service.advance_days_browser(2)
assert service.unpack(service.save_core())==service.unpack(continued_core)
for i,b in enumerate(continued_weeks):assert service.unpack(service.save_week(i))==service.unpack(b)
clear(service)
# Reverse compatibility: old release reads new blobs, retaining replay data.
assert restore(old,new_blobs)==expected_old
check_old_state()
assert old.event(eid)==event and old.replay({'id':eid,'round':'決勝'})==replay
clear(old)
# V19 and V20 backup decode supports mixed compression levels in the same manifest.
keys=['v20-week-test-'+str(i) for i in range(4)]
mixed=[old_blobs[1],new_blobs[2],old_blobs[3],new_blobs[4]]
meta={'version':20,'revision':'test','count':4,'core':new_blobs[0],'weekKeys':keys}
archive={'format':'fws-indexeddb-backup-v1','records':[['current_v20',{'revision':'test'}],['v20-manifest-test',meta]]+list(map(list,zip(keys,mixed)))}
decoded=service.decode_recovery_archive(archive)
assert decoded==old.decode_recovery_archive(archive)
assert decoded['weeks'][0]==service.unpack(old_blobs[1]);del decoded
before=sum(map(len,old_blobs));after=sum(map(len,new_blobs))
assert after<before,(before,after)
print('SAVE_TOTAL_BENCHMARK',json.dumps(dict(weeks=4,days=23,players=15400,previous_bytes=before,optimized_bytes=after,reduction_pct=round(100*(1-after/before),2),previous_save_seconds=round(old_time,4),optimized_save_seconds=round(new_time,4),previous_restore_seconds=round(t0,4),optimized_restore_seconds=round(t1,4))))
print('SAVE_LEGACY_REPACK_BENCHMARK',json.dumps(dict(previous_bytes=sum(original_sizes),optimized_bytes=sum(repack_sizes),seconds=round(repack_time,4))))
print('SAVE LOSSLESS LEGACY FORWARD REVERSE CONTINUATION REPLAY PASS')
