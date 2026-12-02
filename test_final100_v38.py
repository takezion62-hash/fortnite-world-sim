import service,engine,json,copy
service.initial();service.advance_days(7)
s=service.state
assert s['final100_start_week']==1
def check(s):
 for w in s['weeks']:
  for e in w['events']:
   k=e['kind']
   if k in engine.FINAL_100 and w['week']>=s['final100_start_week']:
    cap=engine.FINAL_100[k]
    assert e['final100_rules']==1 and e['qualifier_cap']==cap
    assert len(e['results'])==min(cap,len(e['entrants']))
    assert all(m[1]==1 for row in e['results'] for m in row['matches'])
    assert e['pool']==sum(row['team_prize'] for row in e['results'])
   elif k not in engine.FINAL_100:assert not e.get('final100_rules')
check(s)
assert {k for k in engine.FINAL_100 if k!='unreal_cup'}<={e['kind'] for e in s['weeks'][0]['events']}
assert all(e['qualifier_cap']==engine.victory_caps(s)[e['kind']][e['region']] for e in s['weeks'][0]['events'] if e['kind'] in ('victory_reload','victory_duo_reload'))
assert all(e['qualifier_cap']==16 for e in s['weeks'][0]['events'] if e['kind']=='mobile_series')
assert all(e['pool']==4800 for e in s['weeks'][0]['events'] if e['kind']=='performance')
# Advance into W11: verify the new Unreal qualifier and the unchanged championship/reload rules.
service.advance_days(64);s=service.state;check(s)
unreal=[e for w in s['weeks'] for e in w['events'] if e['kind']=='unreal_cup']
assert unreal and all(len(row['matches'])==8 for e in unreal for row in e['qualifier'])
assert all(len(row['matches'])==10 for e in unreal for row in e['results'])
assert service.event(unreal[0]['id'])['sessions'][0]['stage']=='予選・決勝'
assert service.replay_race_rules(unreal[0],'予選',{},False,len(unreal[0]['entrants']))['cutoff']==min(50,len(unreal[0]['entrants']))
engine.validate(s)
# Old midweek game: leave existing records intact and activate from next week.
service.initial();service.state['final100_start_week']=10**12;service.advance_days(2)
old=json.loads(service.dump());old.pop('final100_start_week');old['rules'].pop('final100_v38')
weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending']);players=copy.deepcopy(old['players'])
service.load(old);assert service.state['final100_start_week']==2 and service.state['weeks']==weeks and service.state['daily_pending']==pending and service.state['players']==players
service.advance_days(5);assert all(not e.get('final100_rules') for e in service.state['weeks'][0]['events'])
service.advance_days(7);check(service.state)
raw=service.dump();service.load(raw);assert service.dump()==raw
print('FINAL100 SINGLE LOBBY RELOAD MOBILE EXCEPTIONS MIGRATION PASS')
