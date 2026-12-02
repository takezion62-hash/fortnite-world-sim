"""Append only public FNCS participants, preserving all existing manifest positions."""
import collections, concurrent.futures, json, pathlib, re, time, unicodedata, urllib.parse, urllib.request, os
ROOT=pathlib.Path(__file__).resolve().parent
manifest_path=ROOT/'roster_expansion_07.json'
initial=json.loads((ROOT/'initial.json').read_text(encoding='utf-8'))
manifest=json.loads(manifest_path.read_text(encoding='utf-8'))
old=initial['players']+manifest['players']
before=len(old)
if before>=5000:raise SystemExit('Already reached 5000; no changes needed')
regions=('EU','NAC','NAW','BR','ME','OCE','ASIA')
counts=collections.Counter(p['home'] for p in old)
baseline=dict(counts)
target={r:max(counts[r],735) for r in regions}
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if unicodedata.category(c)[0] not in ('P','Z','S') and unicodedata.category(c)!='Cf')
known=set(norm(n) for p in old for n in [p['name']]+p.get('aliases',[]) if norm(n))
ids={p['epic_account_id'].lower() for p in old if p.get('epic_account_id')}
added=[];excluded=0;valid_pages=0;failures=0
def fetch(task):
 r,season,division,session,page=task
 event=f'{season}_FNCSDivisionalCup_Division{division}'
 event_id=f'epicgames_{event}_{r}'
 window=f'{event}_{session}_{r}'
 url='https://fnapi.osirion.gg/v1/tournaments/leaderboard?'+urllib.parse.urlencode(dict(leaderboardEventId=event_id,leaderboardEventWindowId=window,page=page))
 try:
  req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'FORTNITE-WORLD-SIM-roster/1.3'})
  with urllib.request.urlopen(req,timeout=15) as res: data=json.load(res)['leaderboard']
  if data.get('leaderboardEventId')!=event_id or data.get('leaderboardEventWindowId')!=window or not isinstance(data.get('entries'),list):raise ValueError('identity mismatch')
  out=[]
  for entry in data['entries']:
   for p in entry.get('players',[]):
    account=str(p.get('accountId','')).lower();name=p.get('username')
    if re.fullmatch('[0-9a-f]{32}',account) and isinstance(name,str) and norm(name) and len(name)<=64:out.append((account,name))
  source=f'https://www.fortnite.com/competitive/events/{event}/?region={r}&round={window}'
  print('FETCH',r,window,page,len(out),flush=True)
  return task,out,source,True
 except Exception as e:
  print('SKIP',r,window,page,type(e).__name__,str(e)[:100],flush=True)
  return task,[],None,False
# The first session was confirmed by the previous successful collection.
# Continue deeper into its leaderboard, then use distinct Division sessions if needed.
windows=[('S41',1,'Week1Day2',range(2,18)),('S41',1,'Week3Day1',range(0,12)),('S41',2,'Week2Day1',range(0,12)),('S40',2,'Week2Day1',range(0,10))]
for season,division,session,pages in windows:
 for page in pages:
  eligible=[r for r in regions if counts[r]<target[r]]
  if not eligible:break
  with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
   results=list(pool.map(fetch,[(r,season,division,session,page) for r in eligible]))
  for task,players,source,ok in results:
   r=task[0];valid_pages+=int(ok);failures+=int(not ok)
   for account,name in players:
    if counts[r]>=target[r]:break
    n=norm(name)
    if account in ids or n in known or any(min(len(n),len(k))>=4 and (n in k or k in n) for k in known):
     excluded+=1;continue
    known.add(n);ids.add(account)
    added.append(dict(name=name,home=r,source_url=source,source_event=f'{season} FNCS Division {division} {session}',home_basis='Historical FNCS Division participation; provisional home region',aliases=[],epic_account_id=account))
    counts[r]+=1
  print('PROGRESS',before+len(added),dict(counts),flush=True)
  if before+len(added)>=sum(target.values()):break
  time.sleep(.5)
 if before+len(added)>=sum(target.values()):break
after=before+len(added)
if after<5000:raise SystemExit(f'Only {after} names verified; refusing to publish incomplete target')
assert len({p['epic_account_id'] for p in added})==len(added)
manifest['players'].extend(added)
manifest['sources']=sorted(set(manifest.get('sources',[])+[p['source_url'] for p in added]))
manifest['version']='1.3-roster'
manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
test=ROOT/'test_tournament_expansion.py';t=test.read_text();needle=f'=={before} and';assert needle in t;t=t.replace(needle,f'=={after} and');test.write_text(t)
index=ROOT/'index.html';h=index.read_text();assert '1.2</span>' in h and 'worker.js?v=12' in h;h=h.replace('1.2</span>','1.3</span>').replace('worker.js?v=12','worker.js?v=13');index.write_text(h)
report=dict(before=before,after=after,added=len(added),excluded=excluded,regions=dict(collections.Counter(p['home'] for p in added)),totals=dict(counts),valid_pages=valid_pages,failed_pages=failures,sources=sorted(set(p['source_url'] for p in added)))
(ROOT/'roster_expansion_report_13.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('ROSTER_RESULT',json.dumps(report,ensure_ascii=False),flush=True)
