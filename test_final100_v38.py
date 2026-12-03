import service,engine,json,copy,math
assert engine.FINAL_100=={'cash':100,'performance':33}
service.initial();service.advance_days(7)
s=service.state;assert s['final100_start_week']==1
def check(s):
 for w in s['weeks']:
  for ev in w['events']:
   k=ev['kind'];r=ev['region']
   if k in engine.FINAL_100 and w['week']>=s['final100_start_week']:
    cap=engine.FINAL_100[k];assert ev['final100_rules']==1 and ev['qualifier_cap']==cap
    assert len(ev['results'])==min(cap,len(ev['entrants']))
    assert all(m[1]==1 for row in ev['results'] for m in row['matches'])
    assert ev['pool']==sum(row['team_prize'] for row in ev['results'])
    assert service.replay_race_rules(ev,'予選',{},False,len(ev['entrants']))['cutoff']==min(cap,len(ev['entrants']))
   elif k not in engine.FINAL_100:
    assert not ev.get('final100_rules')
    if k in engine.MORE_CUPS:assert ev['qualifier_cap']==engine.MORE_CAPS[k][r]
    if k in engine.PLATFORM_CAPS:assert ev['qualifier_cap']==engine.PLATFORM_CAPS[k][r]
    if k=='unreal_cup':
     assert not ev['qualifier'] and len(ev['results'])==len(ev['entrants'])
     assert all(len(row['matches'])==10 for row in ev['results'])
check(s)
events=s['weeks'][0]['events']
assert {'cash','performance','victory_br','victory_duo_br','victory_squad_br','console_victory','mobile_series'}<={ev['kind'] for ev in events}
assert all(ev['qualifier_cap']==engine.victory_caps(s)[ev['kind']][ev['region']] for ev in events if ev['kind'] in engine.VICTORY_LOBBIES)
assert any(len(ev['results'])>100 for ev in events if ev['kind']=='victory_br')
assert all(ev['pool']==4800 for ev in events if ev['kind']=='performance')
# W11: verify Unreal is still a single stage open to all eligible participants.
service.advance_days(64);s=service.state;check(s)
unreal=[ev for w in s['weeks'] for ev in w['events'] if ev['kind']=='unreal_cup']
assert unreal and all(service.event(ev['id'])['sessions'][0]['stage']=='順位決定戦' for ev in unreal)
engine.validate(s)
# Existing midweek saves: no historical change; next-week activation.
service.initial();service.state['final100_start_week']=10**12;service.advance_days(2)
old=json.loads(service.dump());old.pop('final100_start_week');old['rules'].pop('final100_v38')
weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending']);players=copy.deepcopy(old['players'])
service.load(old);assert service.state['final100_start_week']==2 and service.state['weeks']==weeks and service.state['daily_pending']==pending and service.state['players']==players
service.advance_days(5);assert all(not ev.get('final100_rules') for ev in service.state['weeks'][0]['events'])
service.advance_days(7);check(service.state)
raw=service.dump();service.load(raw);assert service.dump()==raw
print('FINAL100 CASH PERFORMANCE AND UNCHANGED VICTORY UNREAL RELOAD MOBILE PASS')
