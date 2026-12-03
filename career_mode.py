"""One optional, user-controlled fictional career in the existing simulation world."""
PLAYER_ID='USER-001'
REGIONS=('EU','NAC','NAW','BR','ASIA','ME','OCE')
SKILLS=('fighting','rotation','endgame','consistency','adaptability')
MODES=('auto','competition','training','rest')
TARGETS=('ALL','cash','team_cash','victory_br','victory_reload','victory_duo_br','victory_squad_br','zb_duo_cash','zb_reload_duo_cash','reload_elite','division','practice','performance','console_cash','console_victory','mobile_series','unreal_cup','championship_cup')
SPECIALTIES=('fighter','rotation','endgame','consistent','overseas','reload','zero_build','solo','team','balanced')
FOCUS={'fighter':'fighting','rotation':'rotation','endgame':'endgame','consistent':'consistency','overseas':'adaptability','reload':'fighting','zero_build':'rotation','solo':'consistency','team':'rotation','balanced':'adaptability'}
# Base / specialty / balanced values. Difficulty affects the created player only.
DIFFICULTIES={'easy':(78,86,80),'normal':(62,70,64),'hard':(50,58,52),'expert':(40,48,42),'hardcore':(30,38,32)}
def config(s):return s.get('career_mode')
def difficulty(s):return (config(s) or {}).get('difficulty','normal')
def ability_floor(s,p):
 # Keep the original AI floor for every existing player and normal career.
 return 20 if p['id']==PLAYER_ID and difficulty(s)=='hardcore' else 40
def initial_abilities(level,specialty):
 if not isinstance(level,str) or level not in DIFFICULTIES:raise ValueError('難易度が不正です')
 base,best,balanced=DIFFICULTIES[level]
 if specialty=='balanced':return {k:float(balanced) for k in SKILLS}
 return {k:float(best if k==FOCUS[specialty] else base) for k in SKILLS}
def difficulty_options():
 return {k:{'base':v[0],'best':v[1],'balanced':v[2]} for k,v in DIFFICULTIES.items()}
def controlled(s,p):return p['id']==PLAYER_ID and config(s) is not None
def default_plan():return {'mode':'auto','focus':'fighting','target':'ALL','region':'HOME'}
def validate_plan(arg):
 if not isinstance(arg,dict) or arg.get('mode') not in MODES or arg.get('focus') not in SKILLS or arg.get('target') not in TARGETS or arg.get('region') not in ('HOME','ALL',*REGIONS):
  raise ValueError('育成方針が不正です')
 return {k:arg[k] for k in ('mode','focus','target','region')}
def create(s,arg):
 import ai,autonomous,division_v12 as dv
 if config(s) or any(p['id']==PLAYER_ID for p in s['players']):raise ValueError('自分の選手は登録済みです')
 if not isinstance(arg,dict):raise ValueError('選手設定が不正です')
 name=arg.get('name');home=arg.get('home');specialty=arg.get('specialty');platform=arg.get('platform')
 if not isinstance(name,str) or not 1<=len(name.strip())<=32 or any(ord(c)<32 for c in name) or home not in REGIONS or specialty not in SPECIALTIES or platform not in ('PC','Console','Mobile'):
  raise ValueError('名前・地域・専門タイプ・端末を確認してください')
 name=name.strip()
 if any(p['name'].casefold()==name.casefold() for p in s['players']):raise ValueError('同じ選手名が登録済みです。別の名前を指定してください')
 level=arg.get('difficulty','normal');focus=FOCUS[specialty];skills=initial_abilities(level,specialty)
 w=s['week'];travel=.24 if specialty=='overseas' else .10
 style={'fighter':'aggressive','rotation':'strategist','consistent':'patient','overseas':'traveler'}.get(specialty,'balanced')
 p=dict(id=PLAYER_ID,name=name,home=home,home_basis='User-created fictional career',real_player=False,source_url=None,aliases=[],source_event='Career mode',source_team_rank=None,source_partner=None,same_display_name_across_regions=False,duo_id=None,duo_chemistry=75.,abilities=skills,potential=97.,form=0,travel_tendency=travel,total=0,overseas=0,wins=0,events_played=0,weekly=[0]*w,lan=0,vr=0,by_event={},by_region={},joined_week=w+1,regional_divisions={r:dv.bottom(r) for r in REGIONS},division=dv.bottom(home))
 p['career']=dict(role='IGL' if specialty in ('rotation','team','zero_build') else 'Fragger',ambition=.8,loyalty=.8,work_ethic=.85,fatigue=0.,morale=70.,focus='balanced',org=None,contract_until=0,salary=0,salary_total=0,duo_since=w,duo_changes=0,org_changes=0,poor_weeks=0,recent_performance=.5,base_travel=travel,rating_history=[round(ai.rating(p),3)]*(w+1),org_history=[],duo_history=[],sim_platform={'primary':platform,'rank':'Unreal','aptitude':1.},autonomy={'style':style,'risk':.7 if specialty=='fighter' else .5,'energy':100.,'goal':'first_prize','focus':focus,'reason':'育成選手の初期方針','regions':{},'history':[],'days':0,'actions':{},'goal_since':w,'goal_baseline':0,'goal_progress':0,'offers_rejected':0,'entry_policy':autonomous.new_entry_policy(),'specialty':specialty})
 plan=default_plan();plan['focus']=focus
 s['players'].append(p);s['roster_size']=len(s['players']);s['career_mode']={'version':1,'player_id':PLAYER_ID,'plan':plan,'difficulty':level}
 return p
def set_plan(s,arg):
 if not config(s):raise ValueError('育成選手を登録してください')
 plan=validate_plan(arg);s['career_mode']['plan']=plan
def entry_decision(s,p,kind,dest,prob,reason):
 # Home Division and already-entered/locked rounds remain existing obligations.
 if not controlled(s,p) or (kind=='division' and dest==p['home']):return prob,reason,False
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
 p=next(p for p in s['players'] if p['id']==PLAYER_ID);a=p['career']['autonomy'];career=p['career']
 rank=next(i for i,row in enumerate(roster,1) if row['id']==PLAYER_ID)
 return {'id':PLAYER_ID,'difficulty':difficulty(s),'name':p['name'],'home':p['home'],'joined_week':p['joined_week'],'active':s['week']>=p['joined_week'],'plan':c['plan'],'specialty':a.get('specialty'),'platform':career['sim_platform']['primary'],'rating':roster[rank-1]['rating'],'rank':rank,'total':p['total'],'overseas':p['overseas'],'wins':p['wins'],'vr':p['vr'],'events_played':p['events_played'],'division':p['division'],'abilities':p['abilities'],'energy':a['energy'],'fatigue':career['fatigue'],'morale':career['morale'],'salary':career['salary'],'salary_total':career['salary_total'],'org':career['org'],'duo':p['duo_id'],'days':a['days'],'history':a['history'][-7:]}
def validate(s):
 c=config(s)
 own=[p for p in s['players'] if p['id']==PLAYER_ID]
 if c is None:assert not own;return True
 assert isinstance(c,dict) and c['version']==1 and c['player_id']==PLAYER_ID and len(own)==1
 assert isinstance(difficulty(s),str) and difficulty(s) in DIFFICULTIES
 assert validate_plan(c['plan'])==c['plan']
 p=own[0];assert p['real_player'] is False and 1<=p['joined_week']<=s['week']+1
 if difficulty(s)=='hardcore':assert all(20<=p['abilities'][k]<=99 for k in SKILLS)
 if s['week']<p['joined_week']:assert p['total']==0 and p['events_played']==0 and not p['duo_id'] and p['career']['autonomy']['days']==0
 return True
