import service,engine,copy,json
v=service.initial();assert v['calendar']['more_cups_start_week']==1
assert len(v['calendar']['more_cups'])==4
assert engine.MORE_CAPS['victory_squad_br']['ASIA']==120
assert engine.event_money('victory_squad_br',{'vr':3},[])==150
assert engine.event_money('victory_duo_br',{'vr':2},[])==200
assert engine.MORE_PRIZES['zb_reload_duo_cash']['ASIA']==[300,250,200,150,100]
assert engine.more_pool('zb_duo_cash','EU')==4000
service.advance_days(7)
old=json.loads(service.dump());old.pop('more_cups_start_week');old['rules'].pop('more_cups_v29')
for k in engine.MORE_PRIZES:old['prize_each_tables'].pop(k)
history=copy.deepcopy(old['weeks'])
v=service.load(old);assert v['calendar']['more_cups_start_week']==2
assert service.state['weeks']==history
v=service.advance_days(14)
events=[e for w in service.state['weeks'] for e in w['events'] if e['kind'] in engine.MORE_CUPS]
assert len(events)==28
for event in events:
 k=event['kind'];r=event['region'];size,lobby,q,f,vr,*_=engine.MORE_CUPS[k]
 assert event['qualifier_cap']==engine.MORE_CAPS[k][r]
 assert len(event['results'])==min(event['qualifier_cap'],len(event['entrants']))
 assert all(len(t)==size for t in event['entrants'])
 assert service.event(event['id'])['rounds']['決勝']
 rules=service.replay({'id':event['id'],'round':'決勝'})['race_rules']
 if vr:assert rules['vr_prize']==vr and all(x['prize_each']==vr*x['vr'] for x in event['results'])
 else:assert rules['prizes'][0]==engine.MORE_PRIZES[k][r][0]
assert engine.validate(service.state)['total']==v['total']
saved=service.dump();service.load(saved);assert service.dump()==saved
print('MORE CUPS PASS',len(events),sum(e['pool'] for e in events))
