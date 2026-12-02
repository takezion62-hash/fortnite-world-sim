import service
service.initial();service.advance_days(2)
ev=next(x for x in service.state['weeks'][0]['events'] if x['kind']=='victory_br')
r=service.replay({'id':ev['id'],'round':'決勝'})['race_rules']
assert r['mode']=='vr' and r['vr_prize']==100 and r['cutoff'] is None
r=service.replay({'id':ev['id'],'round':'予選'})['race_rules']
assert r['cutoff']==ev['qualifier_cap'] and not r['prizes']
pending=next(x for x in service.state['daily_pending'] if x['kind']=='cash_duos')
assert service.replay({'id':pending['id'],'round':'予選'})['race_rules']['cutoff']==50
service.advance_days(1)
ev=next(x for x in service.state['weeks'][0]['events'] if x['kind']=='cash_duos')
r=service.replay({'id':ev['id'],'round':'決勝'})['race_rules']
assert r['cutoff']==25 and r['prizes'][0]==ev['results'][0]['prize_each']
service.advance_days(3)
ev=next(x for x in service.state['weeks'][0]['events'] if x['kind']=='division1')
assert service.replay({'id':ev['id'],'round':'Day 1'})['race_rules']['day_only']
print('RACE RULES PASS')
