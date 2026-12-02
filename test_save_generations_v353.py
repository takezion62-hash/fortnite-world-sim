import service,json
service.initial();service.advance_days(2)
original=json.loads(service.dump());info=service.save_info()
assert info['week']==1 and info['day_offset']==2
keys=['v20-week-test-'+str(i) for i in range(info['week'])]
manifest=dict(version=20,revision='test',count=info['week'],weekKeys=keys,core=service.save_core())
archive=dict(format='fws-indexeddb-backup-v1',records=[['current_v20',{'revision':'test'}],['v20-manifest-test',manifest]]+[[k,service.save_week(i)] for i,k in enumerate(keys)])
assert service.decode_recovery_archive(archive)==original
assert json.loads(service.dump())==original
print('GENERATION ARCHIVE COMPATIBILITY PASS')
