import service, engine, json, copy
from collections import Counter
v=service.initial()
assert v['calendar']['team_cash_start_week']==1
assert all(v['calendar']['pools'][k][r]==size*sum(engine.TEAM_CASH_PRIZES[k][r]) for k,(size,_,_,_) in engine.TEAM_CASH.items() for r in engine.R)
service.advance_days(1);v=service.advance_days(1)
assert v['current_date']=='2026-04-03'
pending=[x for x in service.state['daily_pending'] if x['kind']=='cash_duos']
assert len(pending)==7 and all(len(x['rounds']['予選'])==len(x['entrants']) for x in pending)
assert all(service.event(x['id'])['pool']==0 and '決勝' not in service.event(x['id'])['rounds'] for x in pending)
assert all(p['by_event'].get('cash_duos',0)==0 for p in service.state['players'])
saved=service.dump();service.load(saved);assert service.dump()==saved
v=service.advance_days(1)
assert v['current_date']=='2026-04-04'
events=[x for x in service.state['weeks'][0]['events'] if x['kind']=='cash_duos']
assert len(events)==7 and all(len(x['results'])==50 for x in events)
assert sum(p['by_event'].get('cash_duos',0) for p in service.state['players'])==sum(x['pool'] for x in events)
assert any(p['home']!=x['region'] and p['id'] in row['players'] and row['prize_each']>0 for x in events for row in x['results'] for p in service.state['players'] if p['id'] in row['players'])
assert not any(x['kind']=='cash_duos' for x in service.state['daily_pending'])
# Legacy midweek save: new tournaments start next week, never backfill the missed qualifier.
service.initial();service.advance_days(1);old=json.loads(service.dump());old.pop('team_cash_start_week');old['rules'].pop('team_cash_v17');[old['prize_each_tables'].pop(k) for k in engine.TEAM_CASH]
history=copy.deepcopy(old['weeks']);v=service.load(old);assert v['calendar']['team_cash_start_week']==2
assert service.state['weeks']==history
service.advance_days(6);assert not any(x['kind'] in engine.TEAM_CASH for x in service.state['weeks'][0]['events'])
print('TEAM CASH DAILY, SAVE MIGRATION AND OVERSEAS PAYOUT PASS')
