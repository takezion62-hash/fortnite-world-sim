import copy,json
import editorial,service,engine
def row(ids,rank,points=0,pay=0,vr=0):
 return dict(players=ids,rank=rank,points=points,prize_each=pay,team_prize=pay*len(ids),vr=vr,kills=3)
ps={'a':dict(name='Alpha',home='ASIA',total=100),'b':dict(name='Beta',home='EU',total=200)}
s={};editorial.prepare(s)
ev=dict(id='W0001-ASIA-cash',kind='cash',region='ASIA',pool=200,entrants=[['b']],qualifier=[row(['b'],20)],results=[row(['b'],1,40,200)])
pending=dict(id='W0001-EU-cash_duos',region='EU',kind='cash_duos',last_offset=1,rounds={'予選':[row(['a'],1,100),row(['b'],2,90)]})
articles=editorial.publish(s,1,1,ps,{'a':100,'b':0},[ev],[pending])
by={x['kind']:x for x in articles}
assert set(by)=={'preview','upset','rookie','prize_king','result_report'}
assert by['prize_king']['stats']['previous_leaders']==['a'] and by['prize_king']['stats']['leaders']==['b']
assert by['rookie']['stats']['first_prize']==200 and by['rookie']['stats']['prior_total']==0
assert by['upset']['stats']['qualifier_rank']==20 and by['upset']['stats']['final_rank']==1
assert by['preview']['stats']['next_date']=='2026-04-03' and by['preview']['stats']['gap']==10
assert all(x['date']=='2026-04-02' for x in articles)
assert not editorial.publish(s,1,2,ps,{'a':100,'b':200},[],[])
# Real simulation: article references and numbers must agree with event results.
service.initial();v=service.advance_days(3)
assert any(a['kind']=='rookie' for a in v['editorial'])
assert any(a['kind']=='preview' for a in v['editorial'])
assert any(a['kind']=='prize_king' for a in v['editorial'])
assert len({a['id'] for a in v['editorial']})==len(v['editorial'])
for a in v['editorial']:
 if a['event_id']:
  event=service.event(a['event_id'])
  if a['kind']=='result_report':assert a['stats']['pool']==event['pool']
  if a['kind']=='rookie':
   assert any(a['stats']['player'] in x['players'] and x['prize_each']==a['stats']['first_prize'] for x in event['rounds']['決勝'])
saved=service.dump();service.load(saved);assert service.dump()==saved
prior=copy.deepcopy(service.state['editorial'])
service.advance_days(4);assert service.state['editorial'][:len(prior)]==prior
print('EDITORIAL EVIDENCE, FOUR CATEGORIES, NO FUTURE RESULTS, SAVE ROUND TRIP PASS',len(service.state['editorial']))
