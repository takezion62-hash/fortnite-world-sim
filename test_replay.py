import service,engine
service.initial();v=service.advance_days(2)
ev=next(e for e in service.state['weeks'][0]['events'] if e['kind']=='victory_br')
saved=service.dump()
r=service.replay({'id':ev['id'],'round':'決勝'})
assert r['matches']==3 and len(r['rows'])==len(ev['results'])
for raw,x in zip(ev['results'],r['rows']):
 assert x['players']==raw['players'] and x['final_rank']==raw['rank']
 assert sum(m[4] for m in x['matches'])==raw['points']
 assert sum(m[3] for m in x['matches'])==raw['kills']
 assert sum(m[2]==1 for m in x['matches'])==raw['vr']
 assert ''.join(m[5] for m in x['matches'])==raw['tactics']
pending=next(e for e in service.state['daily_pending'] if e['kind']=='cash_duos')
assert service.replay({'id':pending['id'],'round':'予選'})['matches']==10
try:service.replay({'id':pending['id'],'round':'決勝'})
except ValueError:pass
else:raise AssertionError('future final exposed')
assert service.dump()==saved
service.advance_days(4)
div=next(e for e in service.state['weeks'][0]['events'] if e['kind']=='division1')
one=service.replay({'id':div['id'],'round':'Day 1'})
two=service.replay({'id':div['id'],'round':'Day 2'})
assert one['matches']==two['matches']==11 and two['first_match']==12
assert all(len(x['matches'])==11 for x in two['rows'])
print('MATCH REPLAY: RECORDED DATA, FINAL RANKS, DAY SEGMENTS, NO FUTURE ROUNDS, READ ONLY PASS')
