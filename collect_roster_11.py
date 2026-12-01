import json, urllib.request, urllib.parse, time, unicodedata, re, concurrent.futures, pathlib, collections, sys
ROOT=pathlib.Path(__file__).resolve().parent
manifest_path=ROOT/'roster_expansion_07.json'
initial=json.loads((ROOT/'initial.json').read_text(encoding='utf-8'))
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
before=len(initial['players'])+len(manifest['players'])
regions=('EU','NAC','NAW','BR','ME','OCE','ASIA')
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if unicodedata.category(c)[0] not in ('P','Z','S') and unicodedata.category(c)!='Cf')
known=set(norm(n) for p in initial['players']+manifest['players'] for n in [p['name']]+p.get('aliases',[]) if norm(n))
ids=set(p.get('epic_account_id') for p in manifest['players'] if p.get('epic_account_id'))
# Use the same public tournament endpoint and identity checks as ASIA ON TOUR.
def fetch(region, season, division, session, page):
 event=f'{season}_FNCSDivisionalCup_Division{division}'
 event_id=f'epicgames_{event}_{region}'
 window=f'{event}_{session}_{region}'
 query=urllib.parse.urlencode(dict(leaderboardEventId=event_id,leaderboardEventWindowId=window,page=page))
 url='https://fnapi.osirion.gg/v1/tournaments/leaderboard?'+query
 try:
  with urllib.request.urlopen(urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'FORTNITE-WORLD-SIM-roster/1.1'}),timeout=20) as res: data=json.load(res)['leaderboard']
  if data.get('leaderboardEventId')!=event_id or data.get('leaderboardEventWindowId')!=window or not isinstance(data.get('entries'),list):raise ValueError('identity mismatch')
  out=[]
  for entry in data['entries']:
   for p in entry.get('players',[]):
    account=str(p.get('accountId','')).lower();name=p.get('username')
    if re.fullmatch('[0-9a-f]{32}',account) and isinstance(name,str) and norm(name) and len(name)<=64:
     out.append((account,name))
  source=f'https://www.fortnite.com/competitive/events/{event}/?region={region}&round={window}'
  print('FETCH',region,window,page,len(out),flush=True)
  return out,source
 except Exception as e:
  print('SKIP',region,window,page,type(e).__name__,str(e)[:100],flush=True)
  return [],None
added=[];excluded=0
# Prioritize newer divisional standings and less represented regions. Never infer country from handle.
for season,division,session,pages in [('S41',1,'Week1Day2',4),('S41',1,'Week3Day1',3),('S40',2,'Week2Day1',3),('S41',2,'Week2Day1',3)]:
 for page in range(pages):
  eligible=[r for r in regions if sum(p['home']==r for p in added)<150]
  if not eligible:break
  with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
   results=list(pool.map(lambda r:fetch(r,season,division,session,page),eligible))
  for r,(players,source) in zip(eligible,results):
   for account,name in players:
    if sum(p['home']==r for p in added)>=150:break
    n=norm(name)
    # Conservative containment guard for team tags and suffixes.
    if account in ids or n in known or any(min(len(n),len(k))>=4 and (n in k or k in n) for k in known):
     excluded+=1;continue
    known.add(n);ids.add(account)
    added.append(dict(name=name,home=r,source_url=source,source_event=f'{season} FNCS Division {division} {session}',home_basis='Historical FNCS Division participation; provisional home region',aliases=[],epic_account_id=account))
  if before+len(added)>=3100:break
  time.sleep(.8)
 if before+len(added)>=3100:break
if not added:raise SystemExit('No verified entrants returned; leave roster unchanged')
manifest['players'].extend(added)
manifest['sources']=sorted(set(manifest.get('sources',[])+[p['source_url'] for p in added]))
manifest['version']='1.1-roster'
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
after=before+len(added)
test=ROOT/'test_tournament_expansion.py';t=test.read_text();t=t.replace(f'=={before} and',f'=={after} and');test.write_text(t)
index=ROOT/'index.html';h=index.read_text().replace('1.0</span>','1.1</span>').replace('worker.js?v=10','worker.js?v=11');index.write_text(h)
report=dict(before=before,after=after,added=len(added),excluded=excluded,regions=dict(collections.Counter(p['home'] for p in added)),sources=sorted(set(p['source_url'] for p in added)))
(ROOT/'roster_expansion_report_11.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print('ROSTER_RESULT',json.dumps(report,ensure_ascii=False),flush=True)
