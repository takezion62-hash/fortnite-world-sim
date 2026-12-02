import copy,json,service,engine,format_teams,random
from collections import Counter
# New games: actual different lineups, correctly routed tournaments, deterministic persisted teams.
service.initial()
service.advance_days(2)
s=service.state;ps={p['id']:p for p in s['players']}
assert set(s['format_teams'])==set(format_teams.SLOTS)
groups,chem=format_teams.context(s,ps,s['week'])
assert all(groups[k]['ASIA'] for k in format_teams.SLOTS)
assert len({tuple(t[0]) for t in s['format_teams']['br_duo']}&{tuple(t[0]) for t in s['format_teams']['reload_duo']})<len(s['format_teams']['br_duo'])*.8
assert any(tuple(sorted((p['id'],p['duo_id']))) not in chem['br_duo'] for p in ps.values() if p['duo_id'])
def check_events(s):
 _,chem=format_teams.context(s,{p['id']:p for p in s['players']},s['week'])
 for ev in s['weeks'][-1]['events']+s['daily_pending']:
  slot=format_teams.EVENT_SLOT.get(ev['kind'])
  if slot and ev['kind']!='reload_world':
   assert all(tuple(sorted(t)) in chem[slot] for t in ev['entrants']),(ev['kind'],ev['region'])
check_events(s)
assert any(x['kind']=='cash_duos' for x in s['daily_pending'])
saved=service.dump();service.load(saved);assert service.dump()==saved
p=service.state['players'][0];detail=service.detail(p['id'])
assert len(detail['format_teams'])>=5 and all(any(m['id']==p['id'] for m in t['members']) for t in detail['format_teams'])
teams=copy.deepcopy(service.state['format_teams'])
service.advance_days(5);check_events(service.state)
assert service.state['format_teams']==teams # same lineup all week
assert {'cash_trios','cash_squads','performance','zb_duo_cash','zb_reload_duo_cash'}<={e['kind'] for e in service.state['weeks'][0]['events']}
engine.validate(service.state)
# No per-event chemistry leak: default unchanged; optional strength depends on chosen team.
t=tuple(teams['br_duo'][0][0]);assert t in chem['br_duo']
# Old midweek saves must preserve existing players, pending rounds and all historical records.
service.initial();service.state['format_teams_start_week']=10**12
service.advance_days(2)
old=json.loads(service.dump());old.pop('format_teams_start_week');old.pop('format_teams');old.pop('format_team_changes');old['rules'].pop('format_teams_v37')
weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending']);players=copy.deepcopy(old['players'])
service.load(old);assert service.state['format_teams_start_week']==2 and service.state['weeks']==weeks and service.state['daily_pending']==pending and service.state['players']==players
service.advance_days(5);assert service.state['format_teams']=={}
service.advance_days(2);check_events(service.state)
assert service.state['format_teams']
engine.validate(service.state)
# Force mature low-performing teams, preserve qualified Elite team even if other teams change.
s=service.state;ps={p['id']:p for p in s['players']};locked=s['format_teams']['reload_elite'][0][0];s['elite_slots']=[list(locked)]
for rec in s['format_teams']['reload_elite']:rec[1]=35;rec[3]=0.;rec[4]=10
format_teams.update(s,10,ps)
assert any(rec[0]==locked for rec in s['format_teams']['reload_elite'])
print('FORMAT TEAM INDEPENDENCE ROUTING MIGRATION PERSISTENCE AND ELITE LOCK PASS')
