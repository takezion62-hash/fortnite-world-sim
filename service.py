import json, copy, collections
import engine, ai
from pathlib import Path
state=None
REGIONS=engine.R

def load(data):
 global state
 s=json.loads(data) if isinstance(data,str) else data
 assert s['version']=='0.5';engine.validate(s);ai.validate_careers(s);state=s
 return summary()
def initial():return load(Path('initial.json').read_text(encoding='utf-8'))
def dump():return json.dumps(state,ensure_ascii=False,separators=(',',':'))
def player(p):
 c=p['career'];return dict(id=p['id'],name=p['name'],home=p['home'],total=p['total'],overseas=p['overseas'],lan=p['lan'],weekly=p['weekly'],rating=round(ai.rating(p),2),role=c['role'],org=c['org'],duo=p['duo_id'],last=p['weekly'][-1] if p['weekly'] else 0,salary=c['salary'],salary_total=c['salary_total'],wins=p['wins'],vr=p['vr'],events_played=p['events_played'],duo_changes=c['duo_changes'],org_changes=c['org_changes'])
def calendar_rules(s):
 # The engine uses 12-week seasons. Major/Reload/LAN dates are fixed in advance().
 schedule={k:list(s['rules']['calendar'][k]) for k in ('victory_br','victory_reload','victory_duo_reload','cash')}
 schedule.update(major=[4,8],reload=[10],world=[12])
 tables={'cash':engine.cash,'major':engine.major,'reload':engine.reload,'world':{'LAN':engine.world}}
 pools={k:{r:sum(v)*(2 if k in ('major','world') else 1) for r,v in table.items()} for k,table in tables.items()}
 for k,cap,n in [('victory_br',100,1),('victory_reload',40,1),('victory_duo_reload',20,2)]:
  pools[k]={r:300*n*((engine.CAPS[k][r]+cap-1)//cap) for r in REGIONS}
 return dict(schedule=schedule,pools=pools,qualifier_caps=engine.CAPS,world_quotas=engine.QUOTAS,season_weeks=12)

def summary():
 s=state;ps=s['players'];r=sorted((player(p) for p in ps),key=lambda p:(-p['total'],p['id']));names={p['id']:p['name'] for p in ps};weeks=[];old=0;region={k:0 for k in REGIONS};types=collections.Counter();events=[]
 for p in ps:region[p['home']]+=p['total'];types.update(p['by_event'])
 for w in s['weeks']:
  pool=sum(e['pool'] for e in w['events']);old+=pool;weeks.append({'week':w['week'],'pool':pool,'total':old});
  for e in w['events']:
    events.append(dict(week=w['week'],id=e['id'],kind=e['kind'],region=e['region'],pool=e['pool'],entrants=len(e['entrants']),winner=[names[i] for i in e['results'][0]['players']],prize=e['results'][0]['prize_each']))
 return dict(calendar=calendar_rules(s),week=s['week'],season=s['season'],week_in_season=s['week_in_season'],roster=r,total=sum(p['total'] for p in ps),overseas=sum(p['overseas'] for p in ps),earners=sum(p['total']>0 for p in ps),region=region,types=dict(types),weeks=weeks,events=events,news=s['news'][-700:],newsCounts=dict(collections.Counter(n['kind'] for n in s['news'])),orgs=s['organizations'],eventCount=sum(len(w['events']) for w in s['weeks']))
def detail(id):
 p=next(p for p in state['players'] if p['id']==id);hist=[]
 for w in state['weeks']:
  for e in w['events']:
   match=next((x for x in e['results'] if id in x['players']),None)
   if match:hist.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=match['rank'],prize=match['prize_each'],vr=match['vr'],kills=match['kills'],points=match['points']))
   elif any(id in t for t in e['entrants']):hist.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=None,prize=0,vr=0,kills=0,points=0))
 return dict(**player(p),career=p['career'],abilities=p['abilities'],by_event=p['by_event'],by_region=p['by_region'],history=hist[-200:])
def event(id):
 for w in state['weeks']:
  for e in w['events']:
   if e['id']==id:
    def rows(rs):return [{k:v for k,v in x.items() if k!='matches'} for x in rs]
    out={k:v for k,v in e.items() if k not in ('qualifier','results','stages','entrants')};out['rounds']={'決勝':rows(e['results'])}
    if e['qualifier']:out['rounds']['予選']=rows(e['qualifier'])
    if 'stages' in e:
     for h in e['stages']['heats']:out['rounds']['Heat '+str(h['heat'])]=rows(h['results'])
     out['rounds']['LCQ予選']=rows(e['stages']['lcq']);out['rounds']['Last Chance']=rows(e['stages']['lcl'])
    return out
 raise ValueError('大会が見つかりません')
def advance(n):
 global state
 assert isinstance(n,int) and 1<=n<=12
 candidate=copy.deepcopy(state);engine.advance(candidate,n);state=candidate;return summary()
def dispatch(op,arg=None):
 if op=='state':return summary()
 if op=='advance':return advance(arg)
 if op=='player':return detail(arg)
 if op=='event':return event(arg)
 if op=='export':return dump()
 if op=='import':return load(arg)
 if op=='reset':return initial()
 raise ValueError('unknown operation')
