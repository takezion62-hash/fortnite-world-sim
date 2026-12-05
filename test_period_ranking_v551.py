"""Period awards derived from confirmed results, including LAN exclusion, old archives and page scope."""
import service,collections,copy
service.initial();s=service.state
v=service.period_ranking({})
assert v['trend']==[] and v['sums']=={'total':0,'overseas':0,'lan':0}
service.advance_days_browser(23);s=service.state
before=service.save_core();chunks=[service.save_week(i) for i in range(s['week'])]
home={p['id']:p['home'] for p in s['players']}
for mode,period in [('week',1),('week',s['week']),('season',1)]:
 first=period if mode=='week' else (period-1)*12+1;last=min(s['week'],first+(11 if mode=='season' else 0))
 expected=collections.defaultdict(lambda:[0,0,0])
 for w in s['weeks'][first-1:last]:
  for e in w['events']:
   for row in e['results']:
    for pid in row['players']:
     prize=row['prize_each'];expected[pid][0]+=prize
     if e['region']=='LAN':expected[pid][2]+=prize
     elif e['region']!=home[pid]:expected[pid][1]+=prize
 for metric,index in [('total',0),('overseas',1),('lan',2)]:
  for page in (0,1,99999):
   v=service.period_ranking(dict(mode=mode,period=period,metric=metric,page=page,home='ASIA'))
   ids=sorted((p['id'] for p in s['players'] if p['home']=='ASIA' and p.get('joined_week',1)<=last),key=lambda i:(-expected[i][index],i))
   assert [p['id'] for p in v['rows']]==ids[v['page']*50:v['page']*50+50]
   assert v['sums'][metric]==sum(expected[i][index] for i in ids)
   for p in v['rows']:assert [p[k] for k in ('total','overseas','lan')]==expected[p['id']]
 pid=max(expected,key=lambda i:expected[i][1])
 v=service.period_ranking(dict(mode=mode,period=period,query=pid))
 assert any(p['id']==pid for p in v['rows'])
 v=service.profile_away_weeks(pid,1)
 assert sum(x['overseas'] for x in v['rows'])==next(p['overseas'] for p in s['players'] if p['id']==pid)
# Exact explicit LAN-only/mixed home prize handling using a small independent fixture.
saved=service.state
service.state={'week':1,'day_offset':0,'players':[{'id':'a','name':'A','home':'ASIA'},{'id':'b','name':'B','home':'EU'}],'weeks':[{'events':[{'region':'LAN','results':[{'players':['a','b'],'prize_each':50}]},{'region':'EU','results':[{'players':['a','b'],'prize_each':100}]}]}]}
v=service.period_ranking({'metric':'overseas'})
assert [(x['id'],x['total'],x['overseas'],x['lan']) for x in v['rows']]==[('a',150,100,50),('b',150,0,50)]
service.state=saved;service._period_cache=None
assert service.save_core()==before and [service.save_week(i) for i in range(s['week'])]==chunks
# Repeated paging uses only one period cache and never expands unrelated weeks.
seen=[];original=service.ArchivedWeek.materialize
def counted(self):seen.append(self['week']);return original(self)
service.ArchivedWeek.materialize=counted
try:
 service.period_ranking({'period':1});service.period_ranking({'period':1,'page':1})
 assert seen==[1],seen
 service.period_ranking({'period':2});assert seen==[1,2],seen
finally:service.ArchivedWeek.materialize=original
print('PERIOD RANKING WEEK SEASON AWAY LAN FILTER PAGINATION ARCHIVE SCOPE EXACT SAVE PASS')
