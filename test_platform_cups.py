import service,engine,autonomous,copy,json
v=service.initial()
assert v['calendar']['platform_start_week']==1
assert len(v['calendar']['platform_cups'])==5
assert engine.PLATFORM_PRIZES['mobile_series']['ASIA'][0]==1200
assert engine.PLATFORM_PRIZES['console_cash']['ASIA'][0]==250
assert engine.PLATFORM_PRIZES['unreal_cup']['EU'][0]==10000
assert engine.event_money('console_victory',{'vr':3},[])==300
ps={p['id']:p for p in service.state['players']}
assert {p['career']['sim_platform']['primary'] for p in ps.values()}=={'PC','Console','Mobile'}
p=next(p for p in ps.values() if p['career']['sim_platform']['primary']=='PC')
assert not autonomous.platform_eligible(p,'console_victory') and not autonomous.platform_eligible(p,'mobile_series')
choices=autonomous.platform_choices(service.state,11,0,ps)
assert choices==autonomous.platform_choices(service.state,11,0,ps)
for i,k in choices.items():
 if k in engine.PLATFORM_CUPS:
  assert autonomous.platform_eligible(ps[i],k)
  if engine.PLATFORM_CUPS[k][0]==2:assert choices[ps[i]['duo_id']]==k
service.advance_days(15)
events=[e for w in service.state['weeks'] for e in w['events'] if e['kind'] in engine.PLATFORM_CUPS]
assert {e['kind'] for e in events}=={'mobile_series','console_cash','console_victory'}
ps={p['id']:p for p in service.state['players']}
for r in engine.R:
 seen=set()
 for ev in service.state['weeks'][-1]['events']:
  if ev['region']!=r or ev['kind'] not in (*engine.PLATFORM_CUPS,'victory_br','victory_duo_br'):continue
  ids={i for t in ev['entrants'] for i in t if ps[i]['home']==r}
  if ev['kind'] in engine.PLATFORM_CUPS:
   assert not seen&ids
   assert all(autonomous.platform_eligible(ps[i],ev['kind']) for i in ids)
  seen.update(ids)
saved=service.dump();service.load(saved);assert service.dump()==saved
old=json.loads(saved);old.pop('platform_start_week');old['rules'].pop('platform_v31')
history=copy.deepcopy(old['weeks']);v=service.load(old)
assert v['calendar']['platform_start_week']==4 and service.state['weeks']==history
print('PLATFORM CUPS PASS: eligibility, deterministic choice, overlap, payouts and migration')
