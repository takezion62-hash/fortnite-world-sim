import service,copy,json
service.initial();service.advance_days(2)
original=json.loads(service.dump())
records=[['current_v19',{'version':19,'count':len(original['weeks']),'core':service.save_core()}]]
records.extend(['v19-week-'+str(i),service.save_week(i)] for i in range(len(original['weeks'])))
archive={'format':'fws-indexeddb-backup-v1','records':records}
assert service.decode_recovery_archive(json.dumps(archive))==original
assert service.decode_recovery_archive({'format':archive['format'],'records':[['current',service.dump()]]})==original
assert json.loads(service.dump())==original
print('RAW ARCHIVE LOSSLESS DECODING PASS')
