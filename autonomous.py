"""Local, bounded, deterministic decision policies for fictional game careers."""
import random, statistics, math
import career_mode
from collections import Counter
from datetime import date,timedelta
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
SKILLS=('fighting','rotation','endgame','consistency','adaptability')
GOALS=('first_prize','division_climb','world_title','overseas','consistent','major_title')
STYLES=('aggressive','strategist','balanced','traveler','patient')
SPECIALTIES=('fighter','rotation','endgame','consistent','overseas','reload','zero_build','solo','team','balanced')
SPECIALTY_FOCUS={'fighter':'fighting','rotation':'rotation','endgame':'endgame','consistent':'consistency','overseas':'adaptability','reload':'fighting','zero_build':'rotation','solo':'consistency','team':'rotation'}
SPECIALTY_FAMILIES={'fighter':('victory_br','victory_reload','victory_duo_br','victory_squad_br','zb_duo_cash','zb_reload_duo_cash'),'rotation':('division','practice','major','world'),'endgame':('major','world','performance','victory_br','victory_duo_br','victory_squad_br'),'consistent':('cash','team_cash','practice','division','console_cash','championship_cup'),'reload':('victory_reload','reload','reload_elite','reload_world','zb_reload_duo_cash'),'zero_build':('zb_duo_cash','zb_reload_duo_cash','console_victory','mobile_series'),'solo':('cash','victory_br','reload','mobile_series','console_victory'),'team':('team_cash','practice','performance','division','major','world','victory_duo_br','victory_squad_br','reload_elite','reload_world','zb_duo_cash','zb_reload_duo_cash','console_cash','unreal_cup','championship_cup')}

def clamp(x,a,b):return max(a,min(b,x))
def prepare(s):
 s.setdefault('autonomy_start_week',s['week']+1)
 s.setdefault('entry_policy_start_week',s['week']+1)
 s.setdefault('specialty_start_week',s['week']+1)
 s['rules']['specialty_v39']={'first_week':s['specialty_start_week'],'types':list(SPECIALTIES),'notes':'Fictional individual specializations; evaluate on first eligible week and season boundary; bounded ability and decision effects; existing results unchanged.'}
 for p in s['players']:
  c=p['career']
  if 'sim_platform' not in c:
   rr=random.Random(str(s['seed'])+':platform:'+p['id'])
   platform=rr.choices(('PC','Console','Mobile'),weights=(60,30,10),k=1)[0]
   # Fictional profile, not a claim about a real player's equipment or rank.
   rank=rr.choices(('Gold','Platinum','Diamond','Elite','Champion','Unreal'),weights=(3,5,8,14,20,50),k=1)[0]
   c['sim_platform']={'primary':platform,'rank':rank,'aptitude':round(rr.uniform(.65,1.25),3)}
  if 'autonomy' in c:
   c['autonomy'].setdefault('entry_policy',new_entry_policy())
   continue
  rng=random.Random(str(s['seed'])+':agent:'+p['id'])
  style=rng.choice(STYLES)
  c['autonomy']={'style':style,'risk':round(rng.uniform(.2,.95),3),'energy':100.,'goal':'first_prize' if not p['total'] else 'consistent','focus':min(SKILLS,key=lambda k:p['abilities'][k]),'reason':'初期方針','regions':{},'history':[],'days':0,'actions':{},'goal_since':s['week'],'goal_baseline':p['total'],'goal_progress':0,'offers_rejected':0,'entry_policy':new_entry_policy()}
 return s

# v2.8: bounded preference learning and coordinated tournament registration.
FAMILIES=('victory_br','victory_reload','cash','team_cash','division','practice','performance','major','reload','world','victory_duo_br','victory_squad_br','zb_duo_cash','zb_reload_duo_cash','reload_elite','reload_world','mobile_series','console_cash','console_victory','unreal_cup','championship_cup')
def new_entry_policy():
 return {'families':{},'entered_home':0,'entered_away':0,'skipped_home':0,'declined_away':0,'last':None,'reasons':{}}
def family(kind):
 if kind.startswith('division'):return 'division'
 if kind.startswith('cash_'):return 'team_cash'
 if kind in ('victory_reload','victory_duo_reload'):return 'victory_reload'
 return kind
def specialty(p):return p['career'].get('autonomy',{}).get('specialty','balanced')
def choose_specialty(p,seed):
 # Reuse already recorded learning. Initial ratings are fictional, not scouting claims.
 c=p['career'];a=c['autonomy'];skills=p['abilities'];mean=sum(skills.values())/5
 rr=random.Random(str(seed)+':specialty:'+p['id'])
 scores={k:rr.uniform(-4,4) for k in SPECIALTIES}
 for k,focus in SPECIALTY_FOCUS.items():scores[k]+=.40*(skills[focus]-mean)
 style={'aggressive':'fighter','strategist':'rotation','patient':'consistent','traveler':'overseas','balanced':'balanced'}.get(a['style'])
 scores[style]+=3
 scores['endgame']+=.15*(skills['endgame']-skills['rotation'])
 scores['reload']+=.16*(skills['adaptability']-mean)
 scores['zero_build']+=.16*(skills['fighting']-mean)
 scores['overseas']+=5*(c['base_travel']-.15)
 scores['team']+=3*(c['loyalty']-.5)
 scores['solo']+=3*(a['risk']-.5)
 # Shrink evidence and cap its contribution; one lucky event cannot drive a switch.
 families=a['entry_policy']['families']
 for k,fs in SPECIALTY_FAMILIES.items():
  mem=[families[f] for f in fs if f in families]
  count=sum(m['entries'] for m in mem)
  if count:scores[k]+=6*sum((m['score']-.5)*m['entries'] for m in mem)/(count+12)
 away=[m for r,m in a['regions'].items() if r!=p['home']]
 count=sum(m['entries'] for m in away)
 if count:scores['overseas']+=6*sum((m['score']-.5)*m['entries'] for m in away)/(count+12)
 # Hysteresis preserves identity; reassess only once per 12-week season.
 if a.get('specialty') in scores:scores[a['specialty']]+=3
 return max(SPECIALTIES,key=lambda k:scores[k])
def specialty_preference(p,kind):
 k=specialty(p);f=family(kind)
 # A solo specialist should not favor the duo Reload cup via its shared legacy family.
 if k=='solo' and kind=='victory_duo_reload':return -.045
 if k=='team' and kind=='victory_duo_reload':return .09
 if k=='solo' and (kind.startswith('cash_') or f in ('division','practice','performance','major','world','victory_duo_br','victory_squad_br','reload_elite','reload_world','zb_duo_cash','zb_reload_duo_cash','console_cash','unreal_cup','championship_cup')):return -.045
 if k=='team' and f in ('cash','victory_br','reload','mobile_series','console_victory'):return -.045
 return .09 if f in SPECIALTY_FAMILIES.get(k,()) else 0.
def specialty_strength(p,team_size,reload=False,zero_build=False,away=False):
 # Small bounded modifiers to simulated skill, never to score or prize rules.
 k=specialty(p)
 if k=='reload' and reload:return 2.5
 if k=='zero_build' and zero_build:return 2.5
 if k=='solo' and team_size==1:return 2.
 if k=='team' and team_size>1:return 2.
 if k=='overseas' and away:return 2.
 return 0.
def preference(p,kind):
 a=p['career']['autonomy'];f=family(kind);m=a['entry_policy']['families'].get(f,{})
 entries=m.get('entries',0)
 # Shrink sparse results towards neutral; a lucky first prize alone is not decisive.
 weight=entries/(entries+5)
 form=(m.get('score',.5)-.5)*weight
 paid=(m.get('paid',0)/max(1,entries))*weight
 goal=a['goal'];style=a['style'];value=.76
 if f=='division' and goal in ('division_climb','major_title'):value+=.18
 if f in ('victory_br','victory_reload','victory_duo_br','victory_squad_br','performance') and goal=='first_prize':value+=.09
 if f in ('cash','team_cash','practice','zb_duo_cash','zb_reload_duo_cash') and goal=='consistent':value+=.12
 if f in ('victory_reload','zb_reload_duo_cash') and style=='aggressive':value+=.08
 if f in ('cash','practice','division') and style in ('patient','strategist'):value+=.06
 if f=='team_cash' and p.get('duo_id'):value+=.035
 return clamp(value+.38*form+.18*paid+specialty_preference(p,kind),.45,.98)
def registration_score(p,kind,dest,load,important=False,minimum=0,pref=None):
 a=p['career']['autonomy'];home=dest==p['home'];energy=a['energy']
 if pref is None:pref=preference(p,kind)
 if home and kind=='division':return 1.,'division_priority'
 pressure=clamp((energy-15)/70,.12,1.)
 # A qualifier or final already entered takes precedence over another optional cup.
 schedule=1/(1+.13*load)
 reserve=.78 if important else 1.
 if home:
  chance=clamp(pref*(.5+.5*pressure)*schedule*reserve,.08,.98)
 else:
  chance=clamp(travel_probability(p,dest,minimum)*(.55+.55*pref)*pressure*schedule*reserve,0,1)
 reason='reserve' if important else 'fatigue' if energy<55 else 'schedule' if load>=2 else 'specialty' if pref>=.85 else 'opportunity'
 return chance,reason
def elite_choice(p,pool,count,locked=False):
 if locked:return 0.
 a=p['career']['autonomy'];skills=p['abilities']
 strength=clamp(.35+((skills['fighting']+skills['adaptability'])/2-40)/70,.15,1.25)
 m=a['entry_policy']['families'].get('reload_elite',{})
 vc=a['entry_policy']['families'].get('victory_reload',{})
 def expected(mem,prior):return (mem.get('prize',0)+5*prior)/(mem.get('entries',0)+5)
 delta=math.log1p(expected(m,pool/max(20,count)*strength))-math.log1p(expected(vc,35*strength))
 goal=.13 if a['goal'] in ('world_title','major_title') else -.05 if a['goal']=='first_prize' else 0
 return clamp(.5+.12*delta+.45*(preference(p,'reload_elite')-preference(p,'victory_duo_reload'))+goal,.12,.9)
def platform_eligible(p,kind):
 profile=p['career']['sim_platform'];primary=profile['primary'];rank=profile['rank']
 if kind=='mobile_series':return primary=='Mobile'
 if kind=='console_cash':return primary=='Console' and rank!='Gold'
 if kind=='console_victory':return primary=='Console'
 if kind=='unreal_cup':return rank=='Unreal'
 return True
def platform_utility(p,kind,pool,field):
 a=p['career']['autonomy'];profile=p['career']['sim_platform']
 m=a['entry_policy']['families'].get(family(kind),{})
 skills=p['abilities'];strength=(skills['fighting']+skills['adaptability']+skills['consistency'])/3
 aptitude=profile['aptitude'] if kind in ('mobile_series','console_cash','console_victory') else 1.
 if kind in ('mobile_series','console_victory'):strength=.5*skills['fighting']+.3*skills['adaptability']+.2*skills['rotation']
 elif kind in ('console_cash','unreal_cup','championship_cup'):strength=.4*skills['consistency']+.35*skills['endgame']+.25*skills['rotation']
 odds=clamp(.5+(strength-55)/45,.15,1.5)
 expected=(m.get('prize',0)+5*pool/max(1,field)*aptitude*odds)/(m.get('entries',0)+5)
 paid=(m.get('paid',0)+1)/(m.get('entries',0)+4)
 return .24*math.log1p(expected)+1.4*preference(p,kind)+.35*paid+.5*(aptitude-1)+.006*strength
def platform_choices(s,w,d,ps):
 import engine
 if w<s.get('platform_start_week',10**12):return {}
 sw=(w-1)%12+1
 active={k:v for k,v in engine.PLATFORM_CUPS.items() if engine.scheduled(s,w,k,v[5]) and d==v[6]}
 if not active:return {}
 rr=random.Random(s['seed']+3100033*w+997*d)
 counts=Counter((p['home'],k) for p in ps.values() for k in active if platform_eligible(p,k))
 home=Counter(p['home'] for p in ps.values());choices={};values={}
 # Pools and eligible field sizes depend on region/event, not on the player.
 pools={}
 for i,p in ps.items():
  r=p['home']
  vals={'victory_br':platform_utility(p,'victory_br',300*math.ceil(home[r]/100),home[r])+rr.uniform(-.8,.8)}
  for k,v in active.items():
   if platform_eligible(p,k):
    key=(r,k)
    if key not in pools:
     pool=engine.platform_pool(k,r)
     if engine.boost_active(s,w,k) and k in engine.BOOST_CASH:pool=v[0]*sum(engine.event_prizes(k,engine.PLATFORM_PRIZES[k][r],True))
     if v[4]:pool=min(pool,v[4]*v[3]*math.ceil(counts[r,k]/v[1]))
     pools[key]=pool
    vals[k]=platform_utility(p,k,pools[key],counts[r,k])+rr.uniform(-.8,.8)
  values[i]=vals
  choices[i]=max((k for k in vals if k=='victory_br' or active[k][0]==1),key=vals.get)
 # Compare feasible duo choices jointly with the two individual alternatives.
 if w>=s.get('format_teams_start_week',10**12):
  import format_teams
  offers=[]
  for kind in active:
   if active[kind][0]!=2:continue
   for members,*_ in s.get('format_teams',{}).get(format_teams.EVENT_SLOT.get(kind),[]):
    i,j=members
    if ps[i]['home']!=ps[j]['home']:continue
    if kind not in values[i] or kind not in values[j]:continue
    utility=.65*(values[i][kind]+values[j][kind])/2+.35*min(values[i][kind],values[j][kind])
    gain=utility-(values[i][choices[i]]+values[j][choices[j]])/2
    if gain>=0:offers.append((gain,kind,i,j))
  used=set()
  for _,kind,i,j in sorted(offers,reverse=True):
   if i in used or j in used:continue
   choices[i]=choices[j]=kind;used.update((i,j))
  return choices
 for i,p in ps.items():
  j=p.get('duo_id')
  if not j or i>=j:continue
  shared=[k for k in active if active[k][0]==2 and k in values[i] and k in values[j]]
  if not shared:continue
  def value(k):return .65*(values[i][k]+values[j][k])/2+.35*min(values[i][k],values[j][k])
  best=max(shared,key=value)
  if value(best)>=(values[i][choices[i]]+values[j][choices[j]])/2:choices[i]=choices[j]=best
 return choices
def make_registration(s,w,d,ps):
 # Per-day ledger is transient, independent RNG prevents registration from using match RNG.
 rng=random.Random(s['seed']+28000019*w+710003*d)
 load=Counter()
 for ev in s.get('daily_pending',[]):
  # Pending rounds cannot be abandoned. Count them as reservations on the next day.
  if ev['last_offset']!=d-1:continue
  rows=ev['rounds']
  ts=ev['entrants']
  if ev['kind'].startswith('cash_') or ev['kind']=='practice':
   q=rows.get('予選',[]);limit=ev.get('qualifier_cap',50);ts=[x['players'] for x in q[:limit]]
  elif ev['kind']=='division1' and '予選 累計' in rows:
   ts=[x['players'] for x in rows['予選 累計'][:50]]
  for t in ts:
   for i in t:load[i]+=1
 sw=(w-1)%12+1;locked={i for t in s['world_slots'] for i in t}
 elite_day=w>=s.get('elite_start_week',10**12) and sw in (2,4,6,8) and d==1
 elite_locked={i for t in s.get('elite_slots',[]) for i in t}
 elite_selection={};elite_members=set();separate=w>=s.get('format_teams_start_week',10**12)
 if elite_day:
  import engine
  counts=Counter(p['home'] for p in ps.values())
  choice_rng=random.Random(s['seed']+3000031*w)
  teams=[tuple(rec[0]) for rec in s.get('format_teams',{}).get('reload_elite',[])] if separate else [(p['id'],p['duo_id']) for p in ps.values() if p.get('duo_id') and p['id']<p['duo_id']]
  for i,j in teams:
   r=ps[i]['home'];pool=sum(engine.ELITE_PRIZES[r])
   probs=[elite_choice(ps[k],pool,counts[r]//2,k in elite_locked) for k in (i,j)]
   elite_selection[(i,j)]=not any(k in elite_locked for k in (i,j)) and choice_rng.random()<.65*statistics.mean(probs)+.35*min(probs)
   if elite_selection[(i,j)]:elite_members.update((i,j))
 platform_selection=platform_choices(s,w,d,ps)
 from engine import PLATFORM_CUPS
 reserved_week=sw in (4,8) and d<=3
 world_week=sw==12
 from format_teams import MIXED_EVENTS, mixed, anchor
 user_id=career_mode.active_id(s)
 # Preference reads learned family results, goal, style and specialty. These
 # are updated only by daily() AFTER all registrations. Keep one kind's
 # cache at a time, bounded by roster size; load/region/energy remain live.
 cached_kind=None;preferences={}
 def pick(t,kind,dest,minimum=0):
  nonlocal cached_kind
  if kind!=cached_kind:preferences.clear();cached_kind=kind
  scored=[]
  for i in t:
   if i not in preferences:preferences[i]=preference(ps[i],kind)
   scored.append(registration_score(ps[i],kind,dest,load[i],reserved_week or (world_week and i in locked),minimum,pref=preferences[i]))
  cross=kind in MIXED_EVENTS and len(t)>1 and mixed(t,ps)
  if cross and dest==anchor(t,ps):
   scored=[(min(.98,prob+.12*clamp((ps[i]['career']['autonomy']['energy']-15)/70,0,1)/(1+.13*load[i])) if ps[i]['home']!=dest else prob,reason) for i,(prob,reason) in zip(t,scored)]
  veto=False
  if user_id in t:
   idx=t.index(user_id);prob,reason,veto=career_mode.entry_decision(s,ps[t[idx]],kind,dest,*scored[idx]);scored[idx]=(prob,reason)
  # New game-only relegation rule makes home attendance a choice when exhausted.
  # Keep legacy probabilities and random draw ordering unchanged before activation.
  if kind=='division' and w>=s.get('division_relegation_start_week',10**12):
   scored=[(min(prob,.82) if ps[i]['home']==dest and ps[i]['career']['autonomy']['energy']<35 and reason!='user_plan' else prob,'fatigue' if ps[i]['home']==dest and ps[i]['career']['autonomy']['energy']<35 and reason!='user_plan' else reason) for i,(prob,reason) in zip(t,scored)]
  # Partners agree on one entry; conservative blend prevents an exhausted teammate being ignored.
  if len(scored)==1:
   # Keep the exact blend arithmetic and RNG draw, but avoid a temporary list.
   chance=scored[0][0];prob=.65*chance+.35*chance
  else:
   chances=[x[0] for x in scored];prob=.65*statistics.mean(chances)+.35*min(chances)
  yes=rng.random()<prob
  if veto:yes=False;prob=0.;scored=[(0.,'user_plan') for _ in t]
  if elite_day and kind in ('reload_elite','victory_duo_reload') and any(ps[i]['home']==dest for i in t):
   allowed=elite_selection.get(tuple(sorted(t)),False) if kind=='reload_elite' else not (any(i in elite_members for i in t) if separate else elite_selection.get(tuple(sorted(t)),False))
   if not allowed:
    yes=False;prob=0.;scored=[(0.,'event_choice') for _ in t]
  if platform_selection and (kind in PLATFORM_CUPS or kind in ('victory_br','victory_duo_br','victory_squad_br')) and any(ps[i]['home']==dest for i in t):
   # Same local session: new cups and the existing BR cups cannot double-book.
   if kind in PLATFORM_CUPS:
    compatible=all(platform_selection.get(i)==kind and platform_eligible(ps[i],kind) for i in t)
   elif kind in ('victory_br','victory_duo_br','victory_squad_br'):
    compatible=all(platform_selection.get(i)=='victory_br' for i in t if ps[i]['home']==dest)
   else:compatible=True
   if not compatible:
    yes=False;prob=0.;scored=[(0.,'event_choice') for _ in t]
  logged_chance=None
  for i,(_,reason) in zip(t,scored):
   p=ps[i];a=p['career']['autonomy']['entry_policy'];home=p['home']==dest
   key=('entered_home' if home else 'entered_away') if yes else ('skipped_home' if home else 'declined_away')
   a[key]+=1
   if yes or home:
    if logged_chance is None:logged_chance=round(prob,3)
    a['last']={'week':w,'day':d,'kind':kind,'region':dest,'entered':yes,'reason':reason,'chance':logged_chance}
    a['reasons'][reason]=a['reasons'].get(reason,0)+1
   if yes:load[i]+=1
  return yes
 return pick
def observe_family(a,kind,score,prize):
 f=family(kind)
 if f not in FAMILIES:return
 m=a['entry_policy']['families'].setdefault(f,{'entries':0,'paid':0,'prize':0,'score':.5})
 m['entries']+=1;m['paid']+=int(prize>0);m['prize']+=prize;m['score']=round(.8*m['score']+.2*score,4)

def plan(s,w,ps):
 locked={i for t in s['world_slots'] for i in t}
 for p in ps.values():
  if career_mode.retired(p,w):continue
  c=p['career'];a=c['autonomy'];old=a['goal']
  if w>=s.get('specialty_start_week',10**12) and p.get('joined_week',1)<=w and ('specialty' not in a or (w-1)%12==0):a['specialty']=choose_specialty(p,s['seed'])
  if p['id'] in locked:goal='world_title';reason='世界大会出場権を獲得'
  elif not p['total']:goal='first_prize';reason='キャリア初賞金を目指す'
  elif a['style']=='traveler' or specialty(p)=='overseas' or (a['risk']>.74 and p['overseas']>p['total']*.18):goal='overseas';reason='海外遠征への志向・獲得実績'
  elif p.get('division',3)>1:goal='division_climb';reason='主戦場のDivision昇格を優先'
  elif c['ambition']>.75 and c['recent_performance']>.55:goal='major_title';reason='直近の好成績からFNCS上位を目指す'
  else:goal='consistent';reason='安定した成績と賞金獲得を目指す'
  if goal!=old:a.update(goal=goal,goal_since=w,goal_baseline=p['total'],goal_progress=0)
  a['reason']=reason
  bonus={'aggressive':'fighting','strategist':'rotation','traveler':'adaptability','patient':'consistency'}.get(a['style'])
  goal_skill={'overseas':'adaptability','world_title':'endgame','consistent':'consistency','division_climb':'rotation','major_title':'endgame'}.get(goal)
  emphasis=SPECIALTY_FOCUS.get(specialty(p))
  a['focus']=min(SKILLS,key=lambda k:p['abilities'][k]-(5 if k==bonus else 0)-(5 if k==goal_skill else 0)-(10 if k==emphasis else 0))
def travel_probability(p,dest,minimum=0):
 c=p['career'];a=c.get('autonomy')
 base=max(minimum,p['travel_tendency'])
 if not a:return clamp(base,0,1)
 mem=a['regions'].get(dest,{})
 # Bounded exploration: prior results and prize success can favor regions, but no hard region cap.
 evidence=mem.get('score',.5)-.5
 factor=(1.25 if a['goal']=='overseas' else 1.0)*(1.15 if a['style']=='traveler' else 1)
 factor*=1+evidence*.9+min(.25,mem.get('paid',0)*.025)
 factor*=.7+.6*a['risk']
 factor*=.55+.45*a['energy']/100
 if specialty(p)=='overseas':factor*=1.35
 return clamp(max(minimum*.6,base*factor),0,1)
def partner_bonus(p,q):
 a=p['career']['autonomy'];b=q['career']['autonomy']
 return (4 if a['goal']==b['goal'] else 0)+ (3 if a['style']!=b['style'] else 0)-4*abs(a['risk']-b['risk'])
def split_factor(p,q,chem):
 a=p['career']['autonomy'];b=q['career']['autonomy']
 return clamp(1+.25*(a['risk']+b['risk']-1)+(.2 if a['goal']!=b['goal'] else -.15)-(.15 if chem>85 else 0),.6,1.5)
def accepts(p,pay,members):
 c=p['career'];a=c['autonomy']
 # Simulated preference for contract pay, team stability and a familiar teammate.
 floor=250+250*c['ambition']+200*a['risk']
 if a['goal']=='world_title':floor+=100
 if p['duo_id'] and any(q['id']==p['duo_id'] for q in members):floor-=200
 yes=pay>=floor
 if not yes:a['offers_rejected']+=1
 return yes
def daily(s,w,d,ps,events,pending):
 workload=Counter();paid=Counter();user_id=career_mode.active_id(s)
 policy_active=w>=s.get('entry_policy_start_week',10**12)
 for ev in events:
  r=ev['region']
  qr={tuple(x['players']):x['rank'] for x in ev['qualifier']}
  finals={tuple(x['players']):x for x in ev['results']}
  qlen=len(qr);qden=max(1,qlen-1);fden=max(1,len(finals)-1);regional=r in REGIONS;kind=ev['kind']
  for team in ev['entrants']:
   t=tuple(team);row=finals.get(t)
   score=.55+.45*(1-(row['rank']-1)/fden) if row else .55*(1-(qr.get(t,qlen)-1)/qden) if qr else .1
   prize=row.get('prize_each',0) if row else 0
   for i in team:
    workload[i]+=1;paid[i]+=prize
    if not policy_active and not regional:continue
    a=ps[i]['career']['autonomy']
    if policy_active:observe_family(a,kind,score,prize)
    if not regional:continue
    m=a['regions'].get(r)
    if m is None:m={'entries':0,'paid':0,'prize':0,'score':.5};a['regions'][r]=m
    m['entries']+=1;m['paid']+=int(prize>0);m['prize']+=prize;m['score']=round(.8*m['score']+.2*score,4)
 for ev in pending:
  if ev['last_offset']==d:
   for team in ev['entrants']:
    for i in team:workload[i]+=1
 today=(date(2026,4,1)+timedelta(days=(w-1)*7+d)).isoformat()
 for i,p in ps.items():
  if career_mode.retired(p,w) or (i==user_id and p.get('joined_week',1)>w):continue
  c=p['career'];a=c['autonomy'];before=a['energy'];load=workload[i];focus=a['focus'];gain=0
  override=career_mode.daily_override(s,p,load) if i==user_id else None
  k=specialty(p);rest_threshold=72 if k=='consistent' else 58 if k=='fighter' else 65
  if load:
   action='competition';reason=f'本日{load}大会・ラウンドに参加';energy=before-(4.5 if k=='consistent' else 5)*load+3
  elif override and override[0]=='rest':
   action='rest';reason='育成：指定した休息';energy=before+35;c['fatigue']=round(max(0,c['fatigue']-8),2)
  elif override and override[0]=='training' and before>=20:
   action='training';focus=override[1];reason='育成：指定した重点練習';energy=before-12
   old=p['abilities'][focus];gain=(.18+.32*before/100)*c['work_ethic']*(1.15 if SPECIALTY_FOCUS.get(k)==focus else 1)
   p['abilities'][focus]=round(min(99,old+gain),2);gain=round(p['abilities'][focus]-old,2)
  elif (override and override[0]=='training') or before<rest_threshold or c['fatigue']>65:
   action='rest';reason='疲労回復を優先';energy=before+22
  else:
   action='training';reason='目標に合わせた重点練習';energy=before-4
   gain=round((.025+.055*c['work_ethic']*(before/100))*(1.25 if SPECIALTY_FOCUS.get(k)==focus else 1),3)
   old=p['abilities'][focus];p['abilities'][focus]=round(min(99,old+gain),2);gain=round(p['abilities'][focus]-old,2)
  a['energy']=round(clamp(energy,0,100),2);a['days']+=1
  a['actions'][action]=a['actions'].get(action,0)+1
  a['goal_progress']=p['total']-a['goal_baseline']
  a['history'].append({'date':today,'action':action,'reason':reason,'focus':focus if action=='training' else None,'gain':gain,'energy':a['energy'],'entries':load,'prize':paid[i]})
  if len(a['history'])>14:del a['history'][:-14]
  skills=p['abilities'];c['rating_history'][-1]=round(sum((skills['fighting']*.29,skills['rotation']*.27,skills['endgame']*.23,skills['consistency']*.15,skills['adaptability']*.06)),3)
def validate(s):
 for p in s['players']:
  a=p['career'].get('autonomy')
  if not a:continue
  assert a['goal'] in GOALS and a['style'] in STYLES and a['focus'] in SKILLS
  if 'specialty' in a:assert a['specialty'] in SPECIALTIES
  if s['week']>=s.get('specialty_start_week',10**12) and s['week']>=s.get('autonomy_start_week',10**12) and p.get('joined_week',1)<=s['week']:assert a.get('specialty') in SPECIALTIES
  assert 0<=a['energy']<=100 and 0<=a['risk']<=1 and len(a['history'])<=14
  assert a['days']==sum(a['actions'].values())
  ep=a.get('entry_policy')
  if ep is not None:
   assert all(isinstance(ep[k],int) and ep[k]>=0 for k in ('entered_home','entered_away','skipped_home','declined_away'))
   assert set(ep['families'])<=set(FAMILIES) and all(m['entries']>=m['paid']>=0 and 0<=m['score']<=1 and m['prize']>=0 for m in ep['families'].values())
  assert all(m['entries']>=m['paid']>=0 and 0<=m['score']<=1 and m['prize']>=0 for m in a['regions'].values())
 return True
