import service,engine,format_teams as ft,copy,json
from collections import Counter
service.initial();service.state['mixed_teams_start_week']=10**12
service.advance_days(2);old=json.loads(service.dump())
old.pop('mixed_teams_start_week');old['rules'].pop('mixed_teams_v52')
weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending']);players=copy.deepcopy(old['players']);teams=copy.deepcopy(old['format_teams'])
v=service.load(old);s=service.state
assert s['mixed_teams_start_week']==2 and s['weeks']==weeks and s['daily_pending']==pending and s['players']==players and s['format_teams']==teams
service.advance_days(5);s=service.state
assert not any(ft.mixed_summary(s).values())
history=copy.deepcopy(s['weeks'])
service.advance_days_browser(1);s=service.state;ps={p['id']:p for p in s['players']}
assert s['weeks'][:1]==history
counts=ft.mixed_summary(s)
assert all(counts[k]>0 for k in ft.MIXED_SLOTS),counts
assert all(counts[k]<=int(.03*len(ps)/ft.SLOTS[k])+1 for k in ft.MIXED_SLOTS)
groups,chem=ft.context(s,ps,s['week'])
for slot,records in s['format_teams'].items():
 seen=set()
 for members,*_ in records:
  assert not seen.intersection(members);seen.update(members)
  assert tuple(members) in groups[slot][ft.anchor(members,ps)]
  if ft.mixed(members,ps):assert slot in ft.MIXED_SLOTS
assert all(ps[p['duo_id']]['home']==p['home'] for p in ps.values() if p['duo_id'])
lineups=copy.deepcopy(s['format_teams'])
service.advance_days_browser(6);s=service.state
assert s['format_teams']==lineups
mixed_events=Counter()
for ev in s['weeks'][-1]['events']:
 k=ev['kind'];r=ev['region']
 for t in ev['entrants']:
  if ft.mixed(t,ps):
   assert k in ft.MIXED_EVENTS
   mixed_events[k]+=1
  if k in engine.PLATFORM_CUPS or k in ('major','reload','reload_elite'):
   assert all(ps[i]['home']==r for i in t)
assert mixed_events and 'cash_duos' in mixed_events and 'victory_duo_reload' in mixed_events,mixed_events
assert engine.validate(s)['total']==sum(p['total'] for p in s['players'])
ft.validate(s)
own=next(rec[0][0] for rec in s['format_teams']['br_duo'] if ft.mixed(rec[0],ps))
team=next(t for t in service.detail(own)['format_teams'] if t['slot']=='br_duo')
assert team['mixed'] and len({m['home'] for m in team['members']})>=2 and team['base_region'] in {m['home'] for m in team['members']}
raw=service.dump();service.load(raw);assert service.dump()==raw
assert service.summary(browser=True)['mixed_team_counts']==counts
service.initial();service.advance_days_browser(1)
assert all(ft.mixed_summary(service.state).values())
assert len(service.state['players'])==len(ps)
print('MIXED TEAMS MIGRATION ENTRY REGION PAYOUT SAVE PASS',counts,dict(mixed_events))
