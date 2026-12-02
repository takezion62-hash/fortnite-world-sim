"""v3.6: append sourced competitive names; never reorder or remove old manifest entries."""
import collections, concurrent.futures, json, pathlib, re, time, unicodedata, urllib.parse, urllib.request
ROOT=pathlib.Path(__file__).resolve().parent
path=ROOT/'roster_expansion_07.json'
initial=json.loads((ROOT/'initial.json').read_text(encoding='utf-8'))
manifest=json.loads(path.read_text(encoding='utf-8'))
old=initial['players']+manifest['players']
before=len(old)
regions=('EU','NAC','NAW','BR','ME','OCE','ASIA')
counts=collections.Counter(p['home'] for p in old)
baseline=dict(counts)
target={r:max(counts[r],2000) for r in regions}
def norm(s):
 return ''.join(c for c in unicodedata.normalize('NFKC',s).lower() if unicodedata.category(c)[0] not in ('P','Z','S') and unicodedata.category(c)!='Cf')
known=set()
grams=collections.defaultdict(set)
def remember(n):
 if not n:return
 known.add(n)
 for i in range(len(n)-3):grams[n[i:i+4]].add(n)
def duplicate(n):
 if n in known:return True
 possible=set()
 for i in range(len(n)-3):possible.update(grams.get(n[i:i+4],()))
 return any(n in k or k in n for k in possible)
for p in old:
 for n in [p['name']]+p.get('aliases',[]):remember(norm(n))
ids={p['epic_account_id'].lower() for p in old if p.get('epic_account_id')}
added=[];excluded=0;valid_pages=0;failures=0;empty_pages=0
def fetch(task):
 r,event,session,page=task
 event_id=f'epicgames_{event}_{r}'
 window=f'{event}_{session}_{r}'
 url='https://fnapi.osirion.gg/v1/tournaments/leaderboard?'+urllib.parse.urlencode(dict(leaderboardEventId=event_id,leaderboardEventWindowId=window,page=page))
 for retry in range(2):
  try:
   req=urllib.request.Request(url,headers={'Accept':'application/json','User-Agent':'FORTNITE-WORLD-SIM-roster/3.6'})
   with urllib.request.urlopen(req,timeout=12) as res: data=json.load(res)['leaderboard']
   if data.get('leaderboardEventId')!=event_id or data.get('leaderboardEventWindowId')!=window or not isinstance(data.get('entries'),list):raise ValueError('identity mismatch')
   out=[]
   for entry in data['entries']:
    for p in entry.get('players',[]):
     account=str(p.get('accountId','')).lower();name=p.get('username')
     if re.fullmatch('[0-9a-f]{32}',account) and isinstance(name,str) and norm(name) and len(name)<=64:out.append((account,name))
   source=f'https://www.fortnite.com/competitive/events/{event}/?region={r}&round={window}'
   return task,out,source,True
  except Exception as exc:
   if retry==0 and getattr(exc,'code',None) in (429,500,502,503,504):
    time.sleep(2);continue
   print('SKIP',r,window,page,type(exc).__name__,str(exc)[:90],flush=True)
   return task,[],None,False
# Region-locked FNCS solo Reload qualifiers first; then independent older FNCS division sessions.
# Public source pages are preserved with each account. Regional assignment is provisional.
windows=[
 ('S43_FNCSSoloReloadQualifiers','Qual1Round1Day1',0,80),
 ('S43_FNCSSoloReloadQualifiers','Qual1Round1Day2',0,80),
 ('S43_FNCSSoloReloadQualifiers','Qual1Round2',0,50),
 ('S41_FNCSDivisionalCup_Division1','Week2Day1',0,40),
 ('S41_FNCSDivisionalCup_Division1','Week2Day2',0,40),
 ('S41_FNCSDivisionalCup_Division1','Week3Day2',0,40),
 ('S40_FNCSDivisionalCup_Division1','Week1Day1',0,40),
 ('S39_FNCSDivisionalCup_Division1','Week3Day1',0,40),
]
deadline=time.monotonic()+780
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
 for event,session,start,stop in windows:
  exhausted=set();bad=collections.Counter();stale=collections.Counter()
  for page in range(start,stop,2):
   eligible=[r for r in regions if counts[r]<target[r] and r not in exhausted]
   if not eligible or time.monotonic()>deadline:break
   tasks=[(r,event,session,p) for r in eligible for p in range(page,min(page+2,stop))]
   for task,players,source,ok in pool.map(fetch,tasks):
    r=task[0];valid_pages+=int(ok);failures+=int(not ok);empty_pages+=int(ok and not players)
    if not ok or not players:
     bad[r]+=1
     if bad[r]>=3:exhausted.add(r)
     continue
    bad[r]=0;new=0
    for account,name in players:
     if counts[r]>=target[r]:break
     n=norm(name)
     if account in ids or duplicate(n):
      excluded+=1;continue
     remember(n);ids.add(account)
     added.append(dict(name=name,home=r,source_url=source,source_event=f'{event} {session}',home_basis='Historical region-locked FNCS participation; provisional home region',aliases=[],epic_account_id=account))
     counts[r]+=1;new+=1
    stale[r]=stale[r]+1 if new==0 else 0
    if stale[r]>=8 and page>=8:exhausted.add(r)
   print('PROGRESS',before+len(added),dict(counts),'pages',valid_pages,'errors',failures,flush=True)
   if all(counts[r]>=target[r] for r in regions):break
  if all(counts[r]>=target[r] for r in regions) or time.monotonic()>deadline:break
after=before+len(added)
if len(added)<500:raise SystemExit(f'Only {len(added)} additional names verified; no publication')
assert len({p['epic_account_id'] for p in added})==len(added)
assert len({norm(p['name']) for p in added})==len(added)
old_prefix=list(manifest['players'])
manifest['players'].extend(added)
assert manifest['players'][:len(old_prefix)]==old_prefix
manifest['sources']=sorted(set(manifest.get('sources',[])+[p['source_url'] for p in added]))
manifest['version']='3.6-roster'
path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
for file in ('test_tournament_expansion.py','test_autonomous.py','test_perf_v34.py'):
 f=ROOT/file;t=f.read_text();assert str(before) in t;t=t.replace(str(before),str(after));f.write_text(t)
index=ROOT/'index.html';h=index.read_text();assert '3.5.3</span>' in h and 'worker.js?v=353' in h
h=h.replace('3.5.3</span>','3.6</span>').replace('worker.js?v=353','worker.js?v=36');index.write_text(h)
report=dict(before=before,after=after,added=len(added),excluded=excluded,regions=dict(collections.Counter(p['home'] for p in added)),totals=dict(counts),targets=target,valid_pages=valid_pages,failed_pages=failures,empty_pages=empty_pages,sources=sorted(set(p['source_url'] for p in added)),target_met=all(counts[r]>=target[r] for r in regions))
(ROOT/'roster_expansion_report_36.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print('ROSTER_RESULT',json.dumps(report,ensure_ascii=False),flush=True)
