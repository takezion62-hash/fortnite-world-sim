import service,autonomous as a,tactics,engine,copy,json,collections
service.initial()
s=service.state
assert s['specialty_start_week']==1
p=copy.deepcopy(s['players'][0]);agent=p['career']['autonomy'];agent['style']='balanced';agent['goal']='consistent';agent['energy']=100
def as_type(k):
 q=copy.deepcopy(p);q['career']['autonomy']['specialty']=k;return q
# Demonstrate real behavioral differences with identical abilities and history.
neutral=as_type('balanced');fighter=as_type('fighter');end=as_type('endgame');reload=as_type('reload');zb=as_type('zero_build');solo=as_type('solo');team=as_type('team');away=as_type('overseas');consistent=as_type('consistent')
assert a.preference(reload,'victory_reload')>a.preference(neutral,'victory_reload')
assert a.preference(zb,'zb_duo_cash')>a.preference(neutral,'zb_duo_cash')
assert a.preference(solo,'cash')>a.preference(team,'cash')
assert a.preference(team,'cash_duos')>a.preference(solo,'cash_duos')
dest=next(r for r in engine.R if r!=p['home'])
assert a.travel_probability(away,dest)>a.travel_probability(neutral,dest)
assert a.specialty_strength(reload,2,True)==2.5 and a.specialty_strength(reload,2)==0
assert a.specialty_strength(zb,2,False,True)==2.5
assert a.specialty_strength(team,2)==2 and a.specialty_strength(team,1)==0
assert a.specialty_strength(solo,1)==2 and a.specialty_strength(solo,2)==0
for q,k in ((fighter,'A'),(end,'V')):
 profile=tactics.profile([q['id']],{q['id']:q})
 assert tactics.choose(profile,'points',2,5,8,50,None)==k
for q in (fighter,consistent):
 q['career']['autonomy']['energy']=66;q['career']['fatigue']=0
 a.daily({},1,0,{q['id']:q},[],[])
assert fighter['career']['autonomy']['history'][-1]['action']=='training'
assert consistent['career']['autonomy']['history'][-1]['action']=='rest'
# Deterministic distribution, all eligible players, unchanged browser roster schema.
service.advance_days(1);s=service.state
counts=collections.Counter(a.specialty(p) for p in s['players'])
assert set(counts)==set(a.SPECIALTIES) and sum(counts.values())==14000
assert service.summary(browser=True)['specialty_counts']==dict(counts)
assert set(service.summary(browser=True)['roster'][0])==set(service.BROWSER_PLAYER_FIELDS)
for p in s['players'][:30]:
 assert a.choose_specialty(p,s['seed'])==a.choose_specialty(p,s['seed'])
before={p['id']:a.specialty(p) for p in s['players']}
saved=service.dump();service.load(saved);assert service.dump()==saved
service.advance_days(1);assert all(a.specialty(p)==before[p['id']] for p in service.state['players'])
# Legacy midweek migration: no retroactive specialties and no changed prior results.
service.initial();service.state['specialty_start_week']=10**12;service.advance_days(2)
old=json.loads(service.dump());old.pop('specialty_start_week');old['rules'].pop('specialty_v39')
players=copy.deepcopy(old['players']);weeks=copy.deepcopy(old['weeks']);pending=copy.deepcopy(old['daily_pending'])
service.load(old);assert service.state['specialty_start_week']==2
assert service.state['players']==players and service.state['weeks']==weeks and service.state['daily_pending']==pending
service.advance_days(5);assert all('specialty' not in p['career']['autonomy'] for p in service.state['players'])
service.advance_days_browser(1);s=service.state
assert all(a.specialty(p) in a.SPECIALTIES and 'specialty' in p['career']['autonomy'] for p in s['players'])
assert engine.validate(s)['total']==sum(p['total'] for p in s['players'])
print('SPECIALTY DISTRIBUTION',dict(counts))
print('SPECIALTY DECISION TACTICS LEGACY MIGRATION AND BROWSER PASS')
