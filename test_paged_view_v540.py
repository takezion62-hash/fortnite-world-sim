"""Page responses match the established summary without transferring unrelated rows."""
import service,json
service.initial();service.career_command('career_create',{'name':'Page test','home':'ASIA','specialty':'fighter','platform':'PC','difficulty':'normal','ability_mode':'fixed'})
service.advance_days_browser(23)
s=service.state;legacy=service.summary(browser=True)
core=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
base=service.page_view('base');assert base['rosterCount']==len(legacy['roster'])
assert not {'roster','events','news','editorial','orgs'}&base.keys()
overview=service.page_view('overview')
for key in ('total','overseas','weeks','region','types','travel','earners','victory_earners','team_cash_earners','eventCount','match_tactics','specialty_counts','newsCounts','mixed_team_counts','autonomy_goals','autonomy_actions'):
 assert overview[key]==legacy[key],key
assert overview['roster']==legacy['roster'][:10] and 'events' not in overview
for sort in ('total','overseas','last','rating','lan'):
 for region,query in [('ALL',''),('ASIA','a'),('EU','nonexistentquery')]:
  rows=sorted((p for p in legacy['roster'] if (region=='ALL' or p['home']==region) and query in p['name'].lower()),key=lambda p:(-p[sort],p['id']))
  for requested in (0,1,9999):
   v=service.page_view('ranking',dict(region=region,query=query,sort=sort,page=requested))
   index=min(requested,max(0,(len(rows)-1)//50))
   assert v['roster']==rows[index*50:index*50+50] and v['rankingPage']==index and v['rankingCount']==len(rows)
   assert 'events' not in v
assert service.page_view('career')['career_mode']==legacy['career_mode']
assert service.page_view('teams')['roster']==[p for p in legacy['roster'] if p['org']]
for w in range(1,s['week']+1):
 for section in ('results','live'):
  v=service.page_view(section,{'week':w})
  assert v['events']==[e for e in legacy['events'] if e['week']==w] and 'roster' not in v
v=service.page_view('calendar',{'first':2,'last':3});assert v['calendar']==legacy['calendar']
assert v['events']==[e for e in legacy['events'] if 2<=e['week']<=3]
for filt in ('ALL','EDITORIAL','duo'):
 rows=[n for n in service.scoped_news(s) if filt=='ALL' or (bool(n.get('title')) if filt=='EDITORIAL' else n['kind']==filt)]
 v=service.page_view('news',{'filter':filt,'page':1});index=min(1,max(0,(len(rows)-1)//20))
 assert v['newsEntries']==rows[index*20:index*20+20] and v['newsCount']==len(rows)
 assert all(i in v['names'] for n in v['newsEntries'] for i in n.get('players',[]))
eid=legacy['events'][0]['id'];pid=legacy['roster'][0]['id']
for op,arg,reference in [('player',pid,service.detail(pid)),('event',eid,service.event(eid)),('replay',{'id':eid,'round':'決勝'},service.replay({'id':eid,'round':'決勝'}))]:
 v=service.page_detail(op,arg);names=v.pop('_names');v.pop('_orgs')
 assert v==reference
 if op=='event':assert all(i in names for rows in v['rounds'].values() for row in rows for i in row['players'])
 if op=='replay':assert all(i in names for row in v['rows'] for i in row['players'])
# New event tables preserve exact ranks, tactics, payout, stage labels and scoped names.
# Cover one representative per kind and pending/completed status in real saved data.
seen_kinds=set()
player_homes={p['id']:p['home'] for p in s['players']}
for meta in legacy['events']:
 key=(meta['kind'],bool(meta.get('in_progress')))
 if key in seen_kinds:continue
 seen_kinds.add(key);ref=service.event(meta['id'])
 first=service.event_table({'id':meta['id']})
 assert first['round_labels']==list(ref['rounds']) and first['round']==next(iter(ref['rounds']))
 assert first['pool']==ref['pool'] and first['sessions']==ref['sessions']
 for round_name,rows in ref['rounds'].items():
  for requested in (0,1,9999):
   v=service.event_table(dict(id=meta['id'],round=round_name,page=requested))
   page=min(requested,max(0,(len(rows)-1)//50))
   assert v['rows']==rows[page*50:page*50+50] and v['count']==len(rows) and v['page']==page,(meta['id'],round_name)
   assert set(v['names'])=={i for r in v['rows'] for i in r['players']}
   assert v['homes']=={i:player_homes[i] for r in v['rows'] for i in r['players']}
  if rows:
   q=rows[0]['players'][0].lower()
   lookup=service.names_for(i for r in rows for i in r['players'])
   expected=[r for r in rows if any(q in i.lower() or q in lookup[i].lower() for i in r['players'])]
   v=service.event_table(dict(id=meta['id'],round=round_name,query=q))
   assert v['rows']==expected[:50] and v['count']==len(expected)
   assert v['homes']=={i:player_homes[i] for r in v['rows'] for i in r['players']}
   if round_name==first['round']:
    assert len(v['rows'])<=50
# Scope check: overview and ranking must not inflate any archived week.
original=service.ArchivedWeek.materialize
seen=[]
def counted(self):seen.append(self['week']);return original(self)
service.ArchivedWeek.materialize=counted
try:
 service.page_view('overview');service.page_view('ranking');assert seen==[]
 import time
 start=time.perf_counter();profile=service.profile_section({'id':pid});fast=time.perf_counter()-start
 assert seen==[] and 'history' not in profile and 'weekly' not in profile
 for section in ('graphs','teams','ai','tactics','prizes'):service.profile_section({'id':pid,'section':section})
 assert seen==[]
 start=time.perf_counter();reference=service.detail(pid);slow=time.perf_counter()-start
 seen.clear();rows=[];cursor=None
 while True:
  part=service.profile_section(dict(id=pid,section='history',cursor=cursor));assert len(part['rows'])<=50;rows.extend(part['rows']);cursor=part['cursor']
  if cursor is None:break
 assert rows==list(reversed(reference['history']))
 print('PROFILE_LAZY_BENCHMARK',json.dumps(dict(weeks=s['week'],base_bytes=len(json.dumps(profile).encode()),legacy_bytes=len(json.dumps(reference).encode()),base_seconds=round(fast,5),legacy_seconds=round(slow,5))))
 seen.clear()
 service.page_view('results',{'week':2});assert seen==[2],seen
finally:service.ArchivedWeek.materialize=original
# Read models cannot mutate the saved game. Restore with the new protocol.
assert service.save_core()==core and [service.save_week(i) for i in range(s['week'])]==chunks
service.discard_browser_state();service.restore_begin(core)
for i,b in enumerate(chunks):service.restore_week(b,i<len(chunks)-1)
assert service.restore_finish(browser='paged')==base
assert service.summary(browser=True)==legacy
def size(v):return len(json.dumps(v,ensure_ascii=False,separators=(',',':')).encode())
print('PAGED_PAYLOAD_BENCHMARK',json.dumps(dict(players=base['rosterCount'],weeks=base['week'],previous_bytes=size(legacy),base_bytes=size(base),overview_bytes=size(overview),ranking_bytes=size(service.page_view('ranking')),results_bytes=size(service.page_view('results')),news_bytes=size(service.page_view('news')))))
large=max((e for e in legacy['events'] if not e.get('in_progress')),key=lambda e:e['entrants'])
import time
start=time.perf_counter();full=service.event(large['id']);old_seconds=time.perf_counter()-start
round_name=max(full['rounds'],key=lambda k:len(full['rounds'][k]))
start=time.perf_counter();one=service.event_table(dict(id=large['id'],round=round_name));new_seconds=time.perf_counter()-start
assert one['rows']==full['rounds'][round_name][:50]
print('EVENT_TABLE_BENCHMARK',json.dumps(dict(round=round_name,entries=one['total'],previous_bytes=size(full),page_bytes=size(one),previous_seconds=round(old_seconds,5),page_seconds=round(new_seconds,5))))
print('PAGED BROWSER EXACT SUMMARY RANKING CALENDAR NEWS DETAIL SAVE PASS')
