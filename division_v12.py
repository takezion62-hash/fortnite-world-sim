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

# v5.5 game-only rule: apply at the next newly scheduled Division round.
RELEGATION_PERCENT=10
ABSENCE_LIMIT=2
def relegation_active(s,w):
    return w>=s.get('division_relegation_start_week',10**12)

def prepare_relegation(s):
    s.setdefault('division_relegation_start_week',s['week']+1)
    s['rules']['division_relegation']={'first_week':s['division_relegation_start_week'],'bottom_percent':RELEGATION_PERCENT,'minimum_teams':10,'absence_limit':ABSENCE_LIMIT,'absence_region':'home only','notes':'Game-only; cumulative lower 10%, daily promotion takes priority, one tier per regional cup; no penalty at lowest tier; missed home cup twice, no retroactive changes.'}

def promoted_teams(rows,level):
    if level==1:return set()
    def day_key(row,first,last):
        ms=[m for m in row['matches'] if first<=m[0]<=last]
        return (-sum(m[4] for m in ms),-sum(m[2]==1 for m in ms),-sum(m[3] for m in ms),sum(m[2] for m in ms),row['players'])
    return {tuple(row['players']) for first,last in ((1,11),(12,22)) for row in sorted(rows,key=lambda x:day_key(x,first,last))[:PROMOTION[level]]}

def relegated_teams(rows,region,level,promoted):
    if level>=bottom(region) or len(rows)<10:return set()
    count=(len(rows)*RELEGATION_PERCENT+99)//100
    return {tuple(row['players']) for row in rows[-count:] if tuple(row['players']) not in promoted}

def set_qualification(p,region,new,week,reason):
    old=p['regional_divisions'][region]
    if old==new:return
    p['regional_divisions'][region]=new
    p.setdefault('division_last_change',{})[region]={'week':week,'before':old,'after':new,'reason':reason}
    if region==p['home']:p['division']=new

def apply_movements(rows,ps,region,level,week,promoted):
    relegated=relegated_teams(rows,region,level,promoted)
    for row in rows:
        team=tuple(row['players'])
        target=level-1 if team in promoted else level+1 if team in relegated else level
        row.update(division_before=level,division_after=target,division_players={})
        for pid in team:
            p=ps[pid];old=p['regional_divisions'][region]
            # A stronger partner playing down never loses their higher qualification.
            new=min(old,target) if target<level else target if target>level and old==level else old
            row['division_players'][pid]={'before':old,'after':new}
            set_qualification(p,region,new,week,'promotion' if new<old else 'rank')
    return {'promoted':len(promoted),'relegated':len(relegated)}

def apply_absences(ps,week,entered,held,eligible):
    # Only an actually held home-region Division round is an opportunity.
    for p in ps.values():
        r=p['home']
        if r not in held or not eligible(p,week):continue
        old=p['regional_divisions'][r]
        if p['id'] in entered.get(r,set()) or old==bottom(r):
            p.pop('division_misses',None);continue
        misses=p.get('division_misses',0)+1
        if misses>=ABSENCE_LIMIT:
            set_qualification(p,r,old+1,week,'absence')
            p.pop('division_misses',None)
        else:p['division_misses']=misses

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
    prepare_relegation(s)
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
    assert e['division_rules'] in (2,3)
    if level==1:
        assert len(e['results'])==min(50,len(e['entrants']))
        assert {tuple(x['players']) for x in e['results']}=={tuple(x['players']) for x in e['qualifier'][:50]}
        assert all(len(x['matches'])==22 for x in e['qualifier']) and all(len(x['matches'])==6 for x in e['results'])
        assert e['pool']==sum(TEAM_PRIZES[r][:len(e['results'])])
    else:
        assert not e['qualifier'] and len(e['results'])==len(e['entrants']) and e['pool']==0
        assert all(x['division_before']==level and x['division_after'] in ((level,level-1) if e['division_rules']==2 else (level,level-1,min(bottom(r),level+1))) and len(x['matches'])==22 for x in e['results'])
    if e['division_rules']==3:
        rows=e['qualifier'] if level==1 else e['results']
        promoted=promoted_teams(rows,level);relegated=relegated_teams(rows,r,level,promoted)
        assert e['division_movements']=={'promoted':len(promoted),'relegated':len(relegated)}
        by_team={tuple(x['players']):x for x in rows}
        for row in rows:
            team=tuple(row['players']);target=level-1 if team in promoted else level+1 if team in relegated else level
            assert row['division_before']==level and row['division_after']==target
            assert set(row['division_players'])==set(team)
            for change in row['division_players'].values():
                old,new=change['before'],change['after'];assert 1<=old<=level
                assert new==(min(old,target) if target<level else target if target>level and old==level else old)
        if level==1:
            for row in e['results']:
                q=by_team[tuple(row['players'])]
                assert all(row[k]==q[k] for k in ('division_before','division_after','division_players'))
