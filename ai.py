"""Fictional autonomous career layer. No simulated behavior describes real people."""
import random, math, statistics, copy
import autonomous
import career_mode
from collections import defaultdict, Counter, deque
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
SKILLS=('fighting','rotation','endgame','consistency','adaptability')
ORG_NAMES=('Aurora','Vertex','Orbit','Atlas','Nova','Apex')
def clamp(x,a,b):return max(a,min(b,x))
def rating(p):
 a=p['abilities'];return sum((a['fighting']*.29,a['rotation']*.27,a['endgame']*.23,a['consistency']*.15,a['adaptability']*.06))
def migrate(s):
 assert s['version']=='0.4' and s['week']==0 and len(s['players'])==1068 and all(p['total']==0 for p in s['players'])
 s=copy.deepcopy(s);s['version']='0.5';s['news']=[];s['organizations']={f'{r}-{n}':{'name':f'{n} {r} (SIM)','region':r,'capacity':8,'weekly_budget':16000} for r in REGIONS for n in ORG_NAMES}
 rng=random.Random(s['seed']+505)
 for p in s['players']:
  a=p['abilities'];p['career']={'role':'IGL' if a['rotation']+rng.uniform(-8,8)>a['fighting'] else 'Fragger','ambition':round(rng.uniform(.35,1),3),'loyalty':round(rng.uniform(.2,.95),3),'work_ethic':round(rng.uniform(.4,1),3),'fatigue':round(rng.uniform(0,12),2),'morale':70,'focus':'balanced','org':None,'contract_until':0,'salary':0,'salary_total':0,'duo_since':0,'duo_changes':0,'org_changes':0,'poor_weeks':0,'recent_performance':.5,'base_travel':p['travel_tendency'],'rating_history':[round(rating(p),3)],'org_history':[],'duo_history':[]}
 s['rules']['career_ai']='seeded weekly training, recovery, morale, results-driven duo decisions, fictional organizations; qualified duos locked until LAN; no home-region changes; salary separate from prize money'
 return s

def tick(s,w,autonomous_mode=False):
 rng=random.Random(s['seed']+700001*w);ps={p['id']:p for p in s['players']};news=[];sw=(w-1)%12+1;user_id=career_mode.active_id(s)
 def log(kind,ids,**kwargs):news.append(dict(week=w,kind=kind,players=ids,**kwargs))
 locked={i for t in s['world_slots'] for i in t} if sw!=1 else set()
 for p in ps.values():
  if not career_mode.retired(p,w):continue
  c=p['career'];j=p['duo_id']
  if j:
   q=ps[j]
   for x,other in ((p,j),(q,p['id'])):x['duo_id']=None;x['career']['duo_changes']+=1;x['career']['duo_history'].append({'week':w,'action':'split','partner':other})
   log('split',[p['id'],j],reason='retirement')
  if c['org']:
   old=c['org'];c['org']=None;c['salary']=0;c['contract_until']=0;c['org_history'].append({'week':w,'action':'expire','org':old});log('contract_end',[p['id']],org=old)
 # Prior-week results drive morale, training and pair choices; qualifying together matters.
 perf=defaultdict(list);work=Counter();pair_perf=defaultdict(list);ratings={}
 if s['weeks']:
  for e in s['weeks'][-1]['events']:
   q={tuple(x['players']):x for x in e['qualifier']};f={tuple(x['players']):x for x in e['results']}
   qden=max(1,len(q)-1);fden=max(1,len(f)-1)
   track_pair=e['kind']!='world' and (w-1<s.get('format_teams_start_week',10**12) or e['kind'] in ('major','practice','division1','division2','division3','division4','division5'))
   for t0 in e['entrants']:
    t=tuple(t0);x=f.get(t);y=q.get(t)
    score=(.55+.45*(1-(x['rank']-1)/fden)) if x else (.55*(1-(y['rank']-1)/qden)) if y else .1
    for i in t:work[i]+=1;perf[i].append(score)
    if len(t)==2 and track_pair:pair_perf[frozenset(t)].append(score)
 for p in ps.values():
  if career_mode.retired(p,w):
   value=rating(p);ratings[p['id']]=value;p['career']['rating_history'].append(round(value,3));continue
  c=p['career'];prev=statistics.mean(perf[p['id']]) if perf[p['id']] else .5;c['recent_performance']=round(.65*c['recent_performance']+.35*prev,3);c['poor_weeks']=c['poor_weeks']+1 if c['recent_performance']<.46 else 0
  c['morale']=round(clamp(c['morale']*.8+(45+45*prev)*.2+rng.gauss(0,2),0,100),2)
  c['fatigue']=round(clamp(c['fatigue']+work[p['id']]*2.3-9,0,100),2)
  a=p['abilities'];focus='recovery' if c['fatigue']>28 else (c['autonomy']['focus'] if autonomous_mode else min(SKILLS,key=lambda k:a[k]+rng.uniform(-5,5)));c['focus']=focus
  if focus=='recovery':c['fatigue']=max(0,c['fatigue']-19)
  else:c['fatigue']=min(100,c['fatigue']+4)
  floor=career_mode.ability_floor(p);base_gain=.035+.10*c['work_ethic'];fatigue_factor=1-c['fatigue']/140;potential=p['potential']
  for k in SKILLS:
   gain=(base_gain+.003*(potential-a[k]))*fatigue_factor
   if k==focus:gain+=.16
   if focus=='recovery':gain*=.25
   a[k]=round(clamp(a[k]+gain+rng.gauss(0,.18),floor,99),2)
  p['form']=round(clamp(p['form']*.55+rng.gauss(0,2.8)+(c['morale']-70)*.035-c['fatigue']*.045,-8,8),2)
  p['travel_tendency']=round(clamp(c['base_travel']*(.7+.6*c['ambition'])*(1-c['fatigue']/110)*(1.2-.4*c['recent_performance']),.01,.8),3)
  value=rating(p);ratings[p['id']]=value;c['rating_history'].append(round(value,3))
 # Ratings remain unchanged during matching and organization negotiations.
 # Split mutually, protect global slots and minimum competitive field by re-pairing same week.
 for p in ps.values():
  i=p['id'];j=p['duo_id'];c=p['career']
  if not j or i>j:continue
  q=ps[j];d=q['career'];pair=pair_perf[frozenset((i,j))];observed=statistics.mean(pair) if pair else .6
  target=65+25*observed+ (5 if c['role']!=d['role'] else -3);chem=round(clamp(.85*p['duo_chemistry']+.15*target+rng.gauss(0,1.8),35,99),2);p['duo_chemistry']=q['duo_chemistry']=chem
  if i in locked or j in locked or w-max(c['duo_since'],d['duo_since'])<4:continue
  mismatch=abs(ratings[i]-ratings[j]);prob=clamp(.012+max(0,80-chem)*.004+max(0,.65-observed)*.2+max(0,mismatch-8)*.004+(c['poor_weeks']+d['poor_weeks'])*.009,0,.27)*(1-.55*statistics.mean([c['loyalty'],d['loyalty']]))
  if autonomous_mode:prob*=autonomous.split_factor(p,q,chem)
  if rng.random()<prob*.43:
   for x,other in [(p,j),(q,i)]:x['duo_id']=None;x['career']['duo_changes']+=1;x['career']['duo_history'].append({'week':w,'action':'split','partner':other})
   log('split',[i,j],chemistry=chem,reason='performance/chemistry model')
 free_by_region=defaultdict(list)
 for p in ps.values():
  if not p['duo_id'] and p['id'] not in locked and not career_mode.retired(p,w):free_by_region[p['home']].append(p)
 for r in REGIONS:
  pool=free_by_region[r];rng.shuffle(pool);pool.sort(key=lambda p:ratings[p['id']],reverse=True)
  # Prioritize the user's free agent without breaking existing or qualified duos.
  if career_mode.config(s):
   own=next((p for p in pool if p['id']==user_id),None)
   if own is not None:pool.remove(own);pool.insert(0,own)
  while len(pool)>1:
   p=pool.pop(0);c=p['career'];pr=ratings[p['id']];candidates=pool[:24] if autonomous_mode else pool
   if p['id']==user_id:
    candidates=sorted(pool,key=lambda x:(abs(pr-ratings[x['id']]),x['id']))[:24]
   q=max(candidates,key=lambda x: (autonomous.partner_bonus(p,x) if autonomous_mode else 0)-abs(pr-ratings[x['id']])*1.4+(7 if x['career']['role']!=c['role'] else 0)+rng.uniform(-7,7)-(30 if c['duo_history'] and c['duo_history'][-1]['action']=='split' and c['duo_history'][-1]['partner']==x['id'] and len(pool)>1 else 0));pool.remove(q);i,j=p['id'],q['id'];chem=round(clamp(86-abs(pr-ratings[q['id']])*.6+(4 if c['role']!=q['career']['role'] else -4)+rng.gauss(0,4),45,98),2)
   for x,other in [(p,j),(q,i)]:x['duo_id']=other;x['duo_chemistry']=chem;x['career']['duo_since']=w;x['career']['duo_history'].append({'week':w,'action':'join','partner':other})
   log('duo',[i,j],chemistry=chem)
 # Fictional organizations scout in-region and make bounded contracts. Prize money untouched.
 for p in ps.values():
  c=p['career']
  if c['org'] and c['contract_until']<w:
   old=c['org'];c['org']=None;c['salary']=0;c['org_history'].append({'week':w,'action':'expire','org':old});log('contract_end',[p['id']],org=old)
 members_by_org=defaultdict(list);agents_by_region=defaultdict(list);orgs_by_region=defaultdict(list)
 for p in ps.values():
  if p['career']['org']:members_by_org[p['career']['org']].append(p)
  elif not career_mode.retired(p,w):agents_by_region[p['home']].append(p)
 for k,o in s['organizations'].items():
  if w>=o.get('joined_week',1):orgs_by_region[o['region']].append((k,o))
 for r in REGIONS:
  agents=agents_by_region[r];rng.shuffle(agents);agents.sort(key=lambda p:ratings[p['id']]+12*p['career']['recent_performance']+rng.gauss(0,4),reverse=True);agents=deque(agents)
  orgs=orgs_by_region[r];rng.shuffle(orgs)
  for k,o in orgs:
   members=members_by_org[k];budget=o['weekly_budget']-sum(p['career']['salary'] for p in members);slots=o['capacity']-len(members)
   for _ in range(min(slots,2 if w>1 else 6)):
    if not agents:break
    p=agents[0];c=p['career'];pay=int(clamp(250+(ratings[p['id']]-55)*35+c['recent_performance']*350,250,2200)//25*25)
    if pay>budget:break
    if autonomous_mode and not autonomous.accepts(p,pay,members):
     agents.rotate(-1);continue
    agents.popleft();old=next((h['org'] for h in reversed(c['org_history']) if h['action']=='expire'),None);c['org']=k;c['salary']=pay;c['contract_until']=w+rng.choice([7,11,15]);c['org_changes']+=int(old is not None and old!=k);c['org_history'].append({'week':w,'action':'sign','org':k,'previous':old});budget-=pay;log('transfer' if old and old!=k else 'renew' if old==k else 'sign',[p['id']],org=k,previous=old,salary=pay,until=c['contract_until'])
 for p in ps.values():p['career']['salary_total']+=p['career']['salary']
 s['news'].extend(news);return news

def validate_careers(s):
 ps={p['id']:p for p in s['players']};assert all(len(p['career']['rating_history'])==s['week']+1 for p in ps.values())
 members=defaultdict(list)
 for p in ps.values():
  if p['career']['org']:members[p['career']['org']].append(p)
 for k,o in s['organizations'].items():
  m=members[k];assert len(m)<=o['capacity'] and sum(p['career']['salary'] for p in m)<=o['weekly_budget'];assert all(p['home']==o['region'] for p in m)
 assert len({i for t in s['world_slots'] for i in t})==2*len(s['world_slots'])
 for p in ps.values():
  c=p['career'];assert 0<=c['fatigue']<=100 and 0<=c['morale']<=100 and c['salary_total']>=0;assert c['org'] in s['organizations'] or c['org'] is None
