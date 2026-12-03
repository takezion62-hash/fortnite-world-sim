import service,engine,copy,json,math
assert engine.BOOST_CASH=={'cash','cash_duos','cash_trios','cash_squads','zb_duo_cash','zb_reload_duo_cash','console_cash'}
assert engine.event_money('victory_squad_br',{'vr':3},[])==150
assert engine.event_money('victory_squad_br',{'vr':3},[],True)==300
assert engine.event_money('cash',{'rank':1},[125],True)==188
assert engine.event_money('cash',{'rank':2},[125],True)==0
service.initial()
s=service.state
assert s['prize_boost_start_week']==1
c=service.calendar_rules(s)
for k in engine.BOOST_KINDS:
 for r in engine.R:
  assert c['boosted_pools'][k][r]>=1.5*c['pools'][k][r]
  if k=='victory_squad_br':assert c['boosted_pools'][k][r]==2*c['pools'][k][r]
def check(s,week,boosted):
 evs=s['weeks'][week-1]['events'];kinds=set()
 for ev in evs:
  k=ev['kind'];r=ev['region'];b=boosted and k in engine.BOOST_KINDS
  assert bool(ev.get('prize_boost_rules'))==b
  if k not in engine.BOOST_KINDS:continue
  kinds.add(k)
  table=s['prize_each_tables'].get(k,{}).get(r,[])
  for x in ev['results']:
   legacy=engine.event_money(k,x,table)
   expected=legacy*2 if b and k=='victory_squad_br' else (3*legacy+1)//2 if b else legacy
   assert x['prize_each']==expected
   assert x['team_prize']==expected*len(x['players'])
  assert ev['pool']==sum(x['team_prize'] for x in ev['results'])
  rules=service.replay_race_rules(ev,'決勝',{},False,len(ev['results']))
  if k=='victory_squad_br':assert rules['vr_prize']==(100 if b else 50)
  else:assert rules['prizes']==engine.event_prizes(k,table,b)[:len(ev['results'])]
 assert kinds==engine.BOOST_KINDS
service.state['prize_boost_start_week']=10**12
service.advance_days(2)
old=json.loads(service.dump());old.pop('prize_boost_start_week');old['rules'].pop('prize_boost_v40')
players=copy.deepcopy(old['players']);weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending'])
service.load(old);assert service.state['prize_boost_start_week']==2
assert service.state['players']==players and service.state['weeks']==weeks and service.state['daily_pending']==pending
service.advance_days(5);check(service.state,1,False)
history=copy.deepcopy(service.state['weeks'])
service.advance_days_browser(7);s=service.state
assert s['weeks'][:1]==history
check(s,2,True)
assert engine.validate(s)['total']==sum(p['total'] for p in s['players'])
raw=service.dump();service.load(raw);assert service.dump()==raw
print('PRIZE BOOST CASH 1.5X SQUAD VR 100 LEGACY CALENDAR REPLAY BROWSER PASS')
