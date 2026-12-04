"""Game-only regional FNCS division rules, based on C7S3 official rules."""
import random, statistics
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
ORDER=('OCE','ASIA','ME','EU','BR','NAC','NAW')
SOURCE='https://www.fortnite.com/competitive/rules-guidelines/rules-library/fncs-divisional-cups-chapter-7-season-3-official-rules?region=NAC'
SMALL=[2000,1000,500,400,300]+[200]*15
MID=[3000,2000,1000,600,400]+[300]*5+[200]*10
TEAM_PRIZES={r:SMALL if r in ('ASIA','ME','OCE') else MID for r in REGIONS}
TEAM_PRIZES.update(EU=[10000,5000,2500,2000,1500]+[1000]*2+[800]*3+[600]*10+[400]*20,NAC=[6000,3000,1800,1200,900]+[750]*2+[600]*3+[450]*10+[300]*20)
PRIZES={r:[v//2 for v in vals] for r,vals in TEAM_PRIZES.items()}
PROMOTION={2:50,3:100,4:200,5:400}
NEW_KINDS=('division4','division5')
def bottom(r):return 5 if r in ('EU','NAC') else 3

def prepare(s,rating):
    s.setdefault('division_v12_start',s['week']+1)
    s['prize_each_tables']['division1']=PRIZES
    first=not any('regional_divisions' in p for p in s['players'])
    groups={r:[] for r in REGIONS}
    for p in s['players']:groups[p['home']].append(p)
    for r,ps in groups.items():
        if first or any('regional_divisions' not in p for p in ps):
            ps.sort(key=lambda p:(-rating(p),p['id']))
        for i,p in enumerate(ps):
            if 'regional_divisions' not in p:
                d={x:bottom(x) for x in REGIONS}
                seed=1 if i<max(100,int(len(ps)*.4)) else min(bottom(r),2+int((i-max(100,int(len(ps)*.4)))*max(1,bottom(r)-1)/max(1,len(ps)-max(100,int(len(ps)*.4)))))
                d[r]=min(seed,p.get('division',bottom(r)))
                p['regional_divisions']=d
            p['division']=p['regional_divisions'][r]
        if first:
            byid={p['id']:p for p in ps}
            pairs=[(p,byid[p['duo_id']]) for p in ps if p.get('duo_id') in byid and p['id']<p['duo_id']]
            pairs.sort(key=lambda t:(-statistics.mean(rating(p) for p in t),t[0]['id']))
            for t in pairs[:50]:
                for p in t:p['regional_divisions'][r]=1;p['division']=1
    s['rules']['division_v12']={'source':SOURCE,'home_seed':'simulation ability and previous tier','overseas':'up to one extra region per week; independently earned qualification','promotion':'two daily standings; advancement takes effect next simulated week; no demotion','season':'qualification retained across seasons for save continuity','playin':'unchanged; not gated by Division yet'}
    return s

def run(s,w,ps,duos,record,events,simulate,table,rating):
    rng=random.Random(s['seed']+1200019*w)
    assigned={r:list(duos[r]) for r in REGIONS}
    for r in REGIONS:
        for t in duos[r]:
            if rng.random()<max(.15,statistics.mean(ps[i]['travel_tendency'] for i in t)):
                dest=rng.choice([x for x in REGIONS if x!=r]);assigned[dest].append(t)
    elig={i:dict(p['regional_divisions']) for i,p in ps.items()}
    fatigue={}
    for r in ORDER:
        groups={d:[] for d in range(1,bottom(r)+1)}
        for t in assigned[r]:groups[max(elig[i][r] for i in t)].append(t)
        for level,ts in groups.items():
            if not ts:continue
            kp=2 if level==1 else 0 if level==bottom(r) else 1
            q=simulate(ts,ps,r,rng,22,50,table,kp,fatigue=fatigue)
            if level==1:
                final=simulate([tuple(x['players']) for x in q[:50]],ps,r,rng,6,50,table,4,fatigue=fatigue)
                record('division1',r,ts,q,final,PRIZES[r])
            else:
                promoted=set()
                for day in (0,1):
                    def key(x):
                        ms=x['matches'][day*11:(day+1)*11]
                        return (-sum(m[4] for m in ms),-sum(m[2]==1 for m in ms),-sum(m[3] for m in ms),sum(m[2] for m in ms),x['players'])
                    promoted.update(tuple(x['players']) for x in sorted(q,key=key)[:PROMOTION[level]])
                for x in q:
                    t=tuple(x['players']);new=level-1 if t in promoted else level
                    x.update(division_before=level,division_after=new)
                    for i in t:ps[i]['regional_divisions'][r]=min(elig[i][r],new)
                record('division'+str(level),r,ts,[],q,[])
                events[-1]['division_movements']={'promoted':len(promoted),'relegated':0}
            events[-1]['division_rules']=2
            for t in ts:
                for i in t:fatigue[i]=fatigue.get(i,0)+1
    for p in ps.values():p['division']=p['regional_divisions'][p['home']]

def validate_event(e,ps):
    level=int(e['kind'][-1]);r=e['region'];assert 1<=level<=bottom(r)
    assert e['division_rules']==2
    if level==1:
        assert len(e['results'])==min(50,len(e['entrants']))
        assert {tuple(x['players']) for x in e['results']}=={tuple(x['players']) for x in e['qualifier'][:50]}
        assert all(len(x['matches'])==22 for x in e['qualifier']) and all(len(x['matches'])==6 for x in e['results'])
        assert e['pool']==sum(TEAM_PRIZES[r][:len(e['results'])])
    else:
        assert not e['qualifier'] and len(e['results'])==len(e['entrants']) and e['pool']==0
        assert all(x['division_before']==level and x['division_after'] in (level,level-1) and len(x['matches'])==22 for x in e['results'])
