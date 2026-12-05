"""One optional, user-controlled fictional career in the existing simulation world."""
PLAYER_ID='USER-001'
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
SKILLS=('fighting','rotation','endgame','consistency','adaptability')
MODES=('auto','competition','training','rest')
TARGETS=('ALL','cash','team_cash','victory_br','victory_reload','victory_duo_br','victory_squad_br','zb_duo_cash','zb_reload_duo_cash','reload_elite','division','practice','performance','console_cash','console_victory','mobile_series','unreal_cup','championship_cup')
SPECIALTIES=('fighter','rotation','endgame','consistent','overseas','reload','zero_build','solo','team','balanced')
FOCUS={'fighter':'fighting','rotation':'rotation','endgame':'endgame','consistent':'consistency','overseas':'adaptability','reload':'fighting','zero_build':'rotation','solo':'consistency','team':'rotation','balanced':'adaptability'}
DIFFICULTIES={'easy':(78,86),'normal':(62,70),'hard':(50,58),'expert':(40,48),'hardcore':(30,38)}
ABILITY_MODES=('fixed','random')
def config(s):return s.get('career_mode')
def active_id(s):return (config(s) or {}).get('player_id')
def is_user(p):return p['id'].startswith('USER-') and p.get('source_event')=='Career mode'
def controlled(s,p):return p['id']==active_id(s)
def retired(p,w):return p.get('retire_week',10**12)<=w
def eligible(p,w):return p.get('joined_week',1)<=w and not retired(p,w)
def ability_floor(p):return 20 if is_user(p) and (p.get('career_difficulty')=='hardcore' or (p.get('career_difficulty')=='expert' and p.get('career_ability_mode')=='random')) else 40
def difficulty(s):return (config(s) or {}).get('difficulty','normal')
def difficulty_options():return {k:{'base':b,'best':v,'balanced':b+2} for k,(b,v) in DIFFICULTIES.items()}
def initial_abilities(difficulty,specialty,mode,rng=None):
 import random
 base,best=DIFFICULTIES[difficulty]
 skills={k:float(base) for k in SKILLS};skills[FOCUS[specialty]]=float(best)
 if specialty=='balanced':skills={k:float(base+2) for k in SKILLS}
 if mode=='random':
  rng=rng or random.SystemRandom()
  skills={k:float(max(20,min(99,int(v)+rng.randint(-5,5)))) for k,v in skills.items()}
 return skills
def retire(s,arg):
 c=config(s)
 if not c or not isinstance(arg,dict) or arg.get('player_id')!=c['player_id']:raise ValueError('削除対象を確認してください')
 p=next(p for p in s['players'] if p['id']==c['player_id'])
 if p['joined_week']>s['week']:
  # No entries, teammates or history can exist before the player's first eligible week.
  assert not p['events_played'] and not p['duo_id'] and not p['career']['org']
  s['players'].remove(p);s['roster_size']=len(s['players'])
 else:
  # Keep immutable tournament ledgers and IDs. Finish this week; locked LAN slots defer retirement.
  p['retire_week']=s['week']+1
 s['career_sequence']=max(s.get('career_sequence',0),int(p['id'][5:]))
 s.pop('career_mode')
def defer_locked_retirements(s,w,ps):
 locked={i for t in s.get('world_slots',[])+s.get('elite_slots',[]) for i in t}
 for i in locked:
  p=ps[i]
  if retired(p,w):p['retire_week']=((w-1)//12+1)*12+1

def default_plan():return {'mode':'auto','focus':'fighting','target':'ALL','region':'HOME'}
def validate_plan(arg):
 if not isinstance(arg,dict) or arg.get('mode') not in MODES or arg.get('focus') not in SKILLS or arg.get('target') not in TARGETS or arg.get('region') not in ('HOME','ALL',*REGIONS):
  raise ValueError('育成方針が不正です')
 return {k:arg[k] for k in ('mode','focus','target','region')}
def create(s,arg):
 import ai,autonomous,division_v12 as dv
 if config(s):raise ValueError('自分の選手は登録済みです')
 if not isinstance(arg,dict):raise ValueError('選手設定が不正です')
 name=arg.get('name');home=arg.get('home');specialty=arg.get('specialty');platform=arg.get('platform');difficulty=arg.get('difficulty','normal');mode=arg.get('ability_mode','fixed')
 if not isinstance(difficulty,str) or difficulty not in DIFFICULTIES or mode not in ABILITY_MODES:raise ValueError('難易度・能力設定が不正です')
 if not isinstance(name,str) or not 1<=len(name.strip())<=32 or any(ord(c)<32 for c in name) or home not in REGIONS or specialty not in SPECIALTIES or platform not in ('PC','Console','Mobile'):
  raise ValueError('名前・地域・専門タイプ・端末を確認してください')
 name=name.strip()
 if any(p['name'].casefold()==name.casefold() and not (is_user(p) and 'retire_week' in p) for p in s['players']):raise ValueError('同じ選手名が登録済みです。別の名前を指定してください')
 focus=FOCUS[specialty];skills=initial_abilities(difficulty,specialty,mode)
 seq=max(s.get('career_sequence',0),max((int(p['id'][5:]) for p in s['players'] if is_user(p)),default=0))+1
 pid=f'USER-{seq:03d}'
 w=s['week'];travel=.24 if specialty=='overseas' else .10
 style={'fighter':'aggressive','rotation':'strategist','consistent':'patient','overseas':'traveler'}.get(specialty,'balanced')
 p=dict(id=pid,name=name,home=home,home_basis='User-created fictional career',real_player=False,source_url=None,aliases=[],source_event='Career mode',source_team_rank=None,source_partner=None,same_display_name_across_regions=False,duo_id=None,duo_chemistry=75.,abilities=skills,potential=97.,form=0,travel_tendency=travel,total=0,overseas=0,wins=0,events_played=0,weekly=[0]*w,lan=0,vr=0,by_event={},by_region={},joined_week=w+1,regional_divisions={r:dv.bottom(r) for r in REGIONS},division=dv.bottom(home))
 p['career']=dict(role='IGL' if specialty in ('rotation','team','zero_build') else 'Fragger',ambition=.8,loyalty=.8,work_ethic=.85,fatigue=0.,morale=70.,focus='balanced',org=None,contract_until=0,salary=0,salary_total=0,duo_since=w,duo_changes=0,org_changes=0,poor_weeks=0,recent_performance=.5,base_travel=travel,rating_history=[round(ai.rating(p),3)]*(w+1),org_history=[],duo_history=[],sim_platform={'primary':platform,'rank':'Unreal','aptitude':1.},autonomy={'style':style,'risk':.7 if specialty=='fighter' else .5,'energy':100.,'goal':'first_prize','focus':focus,'reason':'育成選手の初期方針','regions':{},'history':[],'days':0,'actions':{},'goal_since':w,'goal_baseline':0,'goal_progress':0,'offers_rejected':0,'entry_policy':autonomous.new_entry_policy(),'specialty':specialty})
 plan=default_plan();plan['focus']=focus
 s['players'].append(p);s['roster_size']=len(s['players']);s['career_sequence']=seq;s['career_mode']={'version':1,'player_id':pid,'plan':plan,'difficulty':difficulty,'ability_mode':mode}
 p['career_difficulty']=difficulty;p['career_ability_mode']=mode;p['initial_abilities']=dict(skills)
 return p
def set_plan(s,arg):
 if not config(s):raise ValueError('育成選手を登録してください')
 plan=validate_plan(arg);s['career_mode']['plan']=plan
def entry_decision(s,p,kind,dest,prob,reason):
 # Home Division and already-entered/locked rounds remain existing obligations.
 if not controlled(s,p) or (kind=='division' and dest==p['home'] and s['week']<s.get('division_relegation_start_week',10**12)):return prob,reason,False
 plan=config(s)['plan'];mode=plan['mode']
 if mode in ('training','rest'):return 0.,'user_plan',True
 if mode=='auto':return prob,reason,False
 from autonomous import family
 target=plan['target'];region=plan['region']
 if (target!='ALL' and target!=family(kind)) or (region=='HOME' and dest!=p['home']) or (region not in ('HOME','ALL') and dest!=region):
  return 0.,'user_plan',True
 # Selected local/explicit-region cup is a priority, but teammates and platform choices still apply.
 if region!='ALL' or dest==p['home']:return 1.,'user_plan',False
 return prob,'user_plan',False
def daily_override(s,p,load):
 if not controlled(s,p) or load:return None
 plan=config(s)['plan']
 if plan['mode']=='rest':return 'rest',None
 if plan['mode']=='training':return 'training',plan['focus']
 return None
def summary(s,roster):
 c=config(s)
 if not c:return None
 pid=c['player_id'];p=next(p for p in s['players'] if p['id']==pid);a=p['career']['autonomy'];career=p['career']
 rank=next(i for i,row in enumerate(roster,1) if row['id']==pid)
 return {'id':pid,'difficulty':c.get('difficulty','normal'),'ability_mode':c.get('ability_mode','fixed'),'name':p['name'],'home':p['home'],'joined_week':p['joined_week'],'active':s['week']>=p['joined_week'],'plan':c['plan'],'specialty':a.get('specialty'),'platform':career['sim_platform']['primary'],'rating':roster[rank-1]['rating'],'rank':rank,'total':p['total'],'overseas':p['overseas'],'wins':p['wins'],'vr':p['vr'],'events_played':p['events_played'],'division':p['division'],'abilities':p['abilities'],'energy':a['energy'],'fatigue':career['fatigue'],'morale':career['morale'],'salary':career['salary'],'salary_total':career['salary_total'],'org':career['org'],'duo':p['duo_id'],'days':a['days'],'history':a['history'][-7:]}
def validate(s):
 c=config(s)
 users=[p for p in s['players'] if is_user(p)]
 own=[p for p in users if 'retire_week' not in p]
 assert all(p['real_player'] is False and all(20<=v<=99 for v in p['abilities'].values()) for p in users)
 assert all(isinstance(p['retire_week'],int) and p['retire_week']>p['joined_week'] for p in users if 'retire_week' in p)
 if c is None:assert not own;return True
 assert isinstance(c,dict) and c['version']==1 and len(own)==1 and c['player_id']==own[0]['id']
 assert c.get('difficulty','normal') in DIFFICULTIES and c.get('ability_mode','fixed') in ABILITY_MODES
 assert validate_plan(c['plan'])==c['plan']
 p=own[0];assert p['real_player'] is False and 1<=p['joined_week']<=s['week']+1
 if s['week']<p['joined_week']:assert p['total']==0 and p['events_played']==0 and not p['duo_id'] and p['career']['autonomy']['days']==0
 return True
