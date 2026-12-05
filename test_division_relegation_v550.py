"""Division promotion/relegation, absence, migration, and real daily integration."""
import copy,json
import service,division_v12 as dv,engine
def player(i,r='ASIA',d=1):
 return {'id':i,'home':r,'division':d,'regional_divisions':{k:d if k==r else dv.bottom(k) for k in dv.REGIONS}}
ps={str(i):player(str(i)) for i in range(40)}
rows=[{'players':[str(i),str(i+1)],'rank':i//2+1} for i in range(0,40,2)]
ps['38']['regional_divisions']['ASIA']=1
assert dv.apply_movements(rows,ps,'ASIA',1,1,set())=={'promoted':0,'relegated':2}
assert ps['39']['division']==2 and ps['0']['division']==1
# Higher-qualification partner protected; promotion takes priority and lowest tier cannot drop.
ps={str(i):player(str(i),d=2) for i in range(40)}
ps['38']['regional_divisions']['ASIA']=1;ps['38']['division']=1
promoted={tuple(rows[-2]['players'])}
m=dv.apply_movements(rows,ps,'ASIA',2,2,promoted)
assert m=={'promoted':1,'relegated':1} and ps['36']['division']==1 and ps['38']['division']==1 and ps['39']['division']==3
assert not dv.relegated_teams(rows,'ASIA',3,set()) and not dv.relegated_teams(rows[:9],'ASIA',1,set())
p=player('a');q=player('b',d=3);r=player('c','EU',4);players={x['id']:x for x in (p,q,r)}
eligible=lambda p,w:True
dv.apply_absences(players,1,{}, {'ASIA','EU'},eligible)
assert p['division_misses']==1 and r['division_misses']==1 and 'division_misses' not in q
dv.apply_absences(players,2,{'ASIA':{'a'}},{'ASIA'},eligible)
assert 'division_misses' not in p and r['division_misses']==1
dv.apply_absences(players,3,{}, {'ASIA','EU'},eligible)
assert r['division']==5 and r['division_last_change']['EU']['reason']=='absence'
dv.apply_absences(players,4,{}, {'ASIA'},eligible)
assert p['division']==2 and p['division_last_change']['ASIA']['reason']=='absence'
# New game integration, including no historical rewrite after loading a legacy save.
service.initial();assert service.state['division_relegation_start_week']==1
service.advance_days_browser(4)
s=service.state
assert all(e['division_rules']==3 for e in s['daily_pending'] if e['kind'].startswith('division'))
before=service.dump();service.load(before);assert service.dump()==before
service.advance_days_browser(2);s=service.state
events=[e for e in s['weeks'][-1]['events'] if e['kind'].startswith('division')]
assert events and all(e['division_rules']==3 for e in events)
assert sum(e['division_movements']['relegated'] for e in events)>0
for e in events:
 rows=e['qualifier'] if e['kind']=='division1' else e['results']
 assert all('division_players' in row for row in rows)
 v=service.event_table({'id':e['id'],'round':'予選' if e['kind']=='division1' else '決勝'})
 assert v['division_movements']==e['division_movements'] and v['rows']
engine.validate(s)
# An old save starts new rules next week, including one in progress.
raw=json.loads(service.dump());history=copy.deepcopy(raw['weeks']);raw.pop('division_relegation_start_week');raw['rules'].pop('division_relegation')
service.load(raw);assert service.state['division_relegation_start_week']==s['week']+1
assert service.state['weeks']==history
print('DIVISION RELEGATION RANK ABSENCE PROMOTION PRIORITY REGIONAL FLOOR SAVE MIGRATION PASS')
