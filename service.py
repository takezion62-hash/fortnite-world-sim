import json, copy, collections, gzip, base64, io, gc
from collections.abc import Mapping
import engine, ai
import daily_engine
import autonomous
import tactics
import format_teams
import career_mode
from pathlib import Path
state=None
_week_summary_cache={}
REGIONS=engine.R

def expand_roster(s):
 # Add new entrants without rewriting historical events or existing players.
 manifest=json.loads(Path('roster_expansion_07.json').read_text(encoding='utf-8'))
 existing={p['id']:p for p in s['players']}
 import random, unicodedata
 def norm(v):
  return ''.join(c for c in unicodedata.normalize('NFKC',v).lower() if unicodedata.category(c)[0] not in ('P','Z','S') and unicodedata.category(c)!='Cf')
 names=None # Most current saves already contain all expansion IDs.
 for i,entry in enumerate(manifest['players'],1):
  home=entry['home'];pid=f'{home}-X07-{i:04}'
  if pid in existing:
   if existing[pid]['name']!=entry['name'] or existing[pid]['home']!=home:raise ValueError('Roster ID conflict: '+pid)
   continue
  if names is None:names={norm(p['name']) for p in s['players']}
  if norm(entry['name']) in names:continue
  rng=random.Random(s['seed']+707000+i)
  base=rng.uniform(54,76) if 'ASIA ON TOUR' in entry['home_basis'] else rng.uniform(68,84)
  abilities={k:round(max(40,min(94,base+rng.uniform(-8,8))),2) for k in ai.SKILLS}
  travel=round(rng.uniform(.08,.34) if 'ASIA ON TOUR' in entry['home_basis'] else rng.uniform(.025,.16),3)
  p=dict(id=pid,name=entry['name'],home=home,home_basis=entry['home_basis'],real_player=True,source_url=entry['source_url'],aliases=entry.get('aliases',[]),source_event=entry.get('source_event','Roster expansion 0.7'),source_team_rank=None,source_partner=None,same_display_name_across_regions=False,duo_id=None,duo_chemistry=round(rng.uniform(65,90),2),abilities=abilities,potential=round(min(99,max(abilities.values())+rng.uniform(4,17)),2),form=0,travel_tendency=travel,total=0,overseas=0,wins=0,events_played=0,weekly=[0]*s['week'],lan=0,vr=0,by_event={},by_region={},joined_week=s['week']+1)
  p['career']=dict(role='IGL' if abilities['rotation']>=abilities['fighting'] else 'Fragger',ambition=round(rng.uniform(.35,1),3),loyalty=round(rng.uniform(.2,.95),3),work_ethic=round(rng.uniform(.4,1),3),fatigue=0,morale=70,focus='balanced',org=None,contract_until=0,salary=0,salary_total=0,duo_since=s['week'],duo_changes=0,org_changes=0,poor_weeks=0,recent_performance=.5,base_travel=travel,rating_history=[round(ai.rating(p),3)]*(s['week']+1),org_history=[],duo_history=[])
  if entry.get('epic_account_id'):p['epic_account_id']=entry['epic_account_id']
  s['players'].append(p);existing[pid]=p;names.add(norm(p['name']))
 s['roster_size']=len(s['players'])
 s['rules']['roster_expansion_07']='Sourced names; provisional home region; game-only abilities; previous weeks zero padded for new entrants. Existing save history preserved.'
 return s

# Real organization names are labels only; all affiliation and contracts are simulated.
ORG_LABELS = {
  "EU-Aurora": "Team HavoK",
  "EU-Vertex": "XP42",
  "EU-Orbit": "Gentle Mates",
  "EU-Atlas": "BIG",
  "EU-Nova": "T1",
  "EU-Apex": "Lyost Esport",
  "NAC-Aurora": "XSET",
  "NAC-Vertex": "Twisted Minds",
  "NAC-Orbit": "Elite Esports",
  "NAC-Atlas": "Gen.G Esports",
  "NAC-Nova": "Dignitas",
  "NAC-Apex": "Cynapse Esports",
  "NAW-Aurora": "ONIC",
  "NAW-Vertex": "JOGO",
  "NAW-Orbit": "ONEUP ESPORTS",
  "NAW-Atlas": "Void Esports",
  "NAW-Nova": "Team Pulsar",
  "NAW-Apex": "Aurum Esports",
  "BR-Aurora": "LOUD",
  "BR-Vertex": "Hero Base",
  "BR-Orbit": "F4TALITY",
  "BR-Atlas": "VENLY eSports",
  "BR-Nova": "Fluxo W7M",
  "BR-Apex": "SmokeSolid Gaming",
  "ASIA-Aurora": "ZETA DIVISION",
  "ASIA-Vertex": "NEXUS",
  "ASIA-Orbit": "REJECT",
  "ASIA-Atlas": "Riddle",
  "ASIA-Nova": "ENTER FORCE.36",
  "ASIA-Apex": "Crazy Raccoon",
  "ME-Aurora": "Team Falcons",
  "ME-Vertex": "AlUla Club",
  "ME-Orbit": "ROC Esports",
  "ME-Atlas": "RVL eSports",
  "ME-Nova": "F2 Esport",
  "ME-Apex": "21 Esports",
  "OCE-Aurora": "PWR",
  "OCE-Vertex": "JFT Esports",
  "OCE-Orbit": "Hawk Esports",
  "OCE-Atlas": "Loyal Esports",
  "OCE-Nova": "DVS Esports",
  "OCE-Apex": "ZO"
}
ORG_REGION_SOURCES = {
  "EU": "https://fortnitetracker.com/esports?region=EU",
  "NAC": "https://fortnitetracker.com/esports?region=NAC",
  "NAW": "https://fortnitetracker.com/events/powerrankings?platform=PC&region=NAW",
  "BR": "https://fortnitetracker.com/esports?region=BR",
  "ASIA": "https://fortnitetracker.com/esports?region=ASIA",
  "ME": "https://fortnitetracker.com/esports?region=ME",
  "OCE": "https://fortnitetracker.com/esports?region=OCE"
}
ORG_EXTRA_SOURCES = {"BR-Aurora":"https://liquipedia.net/fortnite/Portal:Teams/Brazil","BR-Vertex":"https://liquipedia.net/fortnite/Hero_Base","ME-Aurora":"https://fortnite-esports.fandom.com/wiki/Falcons_Esport","ASIA-Apex":"https://fortnitetracker.com/esports","NAC-Apex":"https://fortnitetracker.com/esports","BR-Apex":"https://fortnitetracker.com/esports"}
# Historical and contemporary Fortnite organizations; recruitment regions are simulated.
ORG_EXPANSION_V33={
 'EU':[
  ("EU-X33-01","Aurora Gaming","https://fortnitetracker.com/esports"),
  ("EU-X33-02","Team Atlantic","https://fortnitetracker.com/esports"),
  ("EU-X33-03","Knights of Shadows","https://fortnitetracker.com/esports"),
  ("EU-X33-04","GameWard","https://fortnitetracker.com/esports"),
  ("EU-X33-05","ZENN eSports","https://fortnitetracker.com/esports"),
  ("EU-X33-06","FLC","https://fortnitetracker.com/esports"),
  ("EU-X33-07","1P Esport","https://liquipedia.net/fortnite/Portal%3ATeams/Europe"),
  ("EU-X33-08","AIGHT","https://liquipedia.net/fortnite/Portal%3ATeams/Europe"),
  ("EU-X33-09","All Gamers Global","https://liquipedia.net/fortnite/Portal%3ATeams/Europe"),
  ("EU-X33-10","Lucky Llamas","https://liquipedia.net/fortnite/Lucky_Llamas"),
 ],
 'NAC':[
  ("NAC-X33-01","7VEN CLUB","https://fortnitetracker.com/esports?region=NAC"),
  ("NAC-X33-02","TYT Esports","https://fortnitetracker.com/esports"),
  ("NAC-X33-03","SORIN","https://fortnitetracker.com/esports"),
  ("NAC-X33-04","100 Thieves","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-05","FaZe Clan","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-06","Complexity Gaming","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-07","Built By Gamers","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-08","Ghost Gaming","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-09","Alliance Esport","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAC-X33-10","Beneath Reality","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
 ],
 'NAW':[
  ("NAW-X33-01","Strive for Greatness","https://fortnitetracker.com/events/powerrankings?country=US&platform=pc&region=NAW&time=current"),
  ("NAW-X33-02","Show No Mercy","https://fortnitetracker.com/events/powerrankings?country=US&platform=pc&region=NAW&time=current"),
  ("NAW-X33-03","Quantum Esports","https://fortnitetracker.com/esports"),
  ("NAW-X33-04","Very Talented","https://fortnitetracker.com/esports"),
  ("NAW-X33-05","Force Esports","https://fortnitetracker.com/esports"),
  ("NAW-X33-06","26 Rising","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAW-X33-07","Agent Gaming","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAW-X33-08","Armada Esports","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAW-X33-09","Azteca Esport","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
  ("NAW-X33-10","ENDLESS","https://liquipedia.net/fortnite/Portal%3ATeams/NA"),
 ],
 'BR':[
  ("BR-X33-01","FURIA","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-02","FUT Esports","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-03","Gremio Esports","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-04","Isurus Gaming","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-05","ShindeN","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-06","T6 eSports","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-07","Team Liquid","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-08","Team South","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-09","Team TRIBE","https://liquipedia.net/fortnite/Portal%3ATeams/Brazil"),
  ("BR-X33-10","Blasters Esports","https://fortnitetracker.com/esports"),
 ],
 'ASIA':[
  ("ASIA-X33-01","LYNX e-sports","https://fortnitetracker.com/esports"),
  ("ASIA-X33-02","QT DIG","https://fortnitetracker.com/esports"),
  ("ASIA-X33-03","xRB","https://fortnitetracker.com/esports"),
  ("ASIA-X33-04","HST","https://fortnitetracker.com/esports"),
  ("ASIA-X33-05","OBI E-sports","https://fortnitetracker.com/esports"),
  ("ASIA-X33-06","VOLARE","https://fortnitetracker.com/esports"),
  ("ASIA-X33-07","S2","https://fortnitetracker.com/esports"),
  ("ASIA-X33-08","IGNUM","https://fortnitetracker.com/esports"),
  ("ASIA-X33-09","Team ONYX","https://fortnitetracker.com/esports"),
  ("ASIA-X33-10","Baron Clan","https://liquipedia.net/fortnite/Portal%3ATeams/Asia"),
 ],
 'ME':[
  ("ME-X33-01","Geekay Esports","https://fortnitetracker.com/esports"),
  ("ME-X33-02","Vision Esports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-03","Warriors ESport","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-04","01 Esports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-05","25 E-Sports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-06","DRAGONS eSports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-07","Ooredoo Thunders","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-08","POWER eSports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-09","The Ultimates","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
  ("ME-X33-10","Triple Esports","https://liquipedia.net/fortnite/Portal%3ATeams/MEA"),
 ],
 'OCE':[
  ("OCE-X33-01","Chrome","https://fortnitetracker.com/esports"),
  ("OCE-X33-02","Overlooked","https://fortnitetracker.com/esports"),
  ("OCE-X33-03","Corlux Esports","https://fortnitetracker.com/events/epicgames_S43_SquadsVictoryCup_OCE?window=S43_SquadsVictoryCup_Event1_Round1_OCE"),
  ("OCE-X33-04","Vengeance Esports","https://fortnitetracker.com/events/epicgames_S43_SquadsVictoryCup_OCE?window=S43_SquadsVictoryCup_Event1_Round1_OCE"),
  ("OCE-X33-05","Coast","https://fortnitetracker.com/events/epicgames_S43_SquadsVictoryCup_OCE?window=S43_SquadsVictoryCup_Event1_Round1_OCE"),
  ("OCE-X33-06","Revenge Esports","https://fortnitetracker.com/events/epicgames_S43_SquadsVictoryCup_OCE?window=S43_SquadsVictoryCup_Event1_Round1_OCE"),
  ("OCE-X33-07","Mindfreak","https://fortnite-esports.fandom.com/wiki/Mindfreak"),
  ("OCE-X33-08","ORDER","https://liquipedia.net/fortnite/ORDER"),
  ("OCE-X33-09","Kanga Esports","https://liquipedia.net/fortnite/Core/Pro_League/Season_1/OCE"),
  ("OCE-X33-10","2AM Esports Oceania","https://fortnite-esports.fandom.com/wiki/Category%3AOceanic_Teams"),
 ],
}
def expand_orgs(s):
 # The switch is persisted to preserve old deterministic replay fixtures; production defaults to enabled.
 if not s.setdefault('org_expansion_v33_enabled',True):return s
 orgs=s['organizations']
 for region,entries in ORG_EXPANSION_V33.items():
  for key,name,source in entries:
   if key not in orgs:
    orgs[key]={'name':name,'region':region,'capacity':8,'weekly_budget':16000,'real_name':True,'source_url':source,'simulated_affiliation':True,'joined_week':s['week']+1,'expansion':'3.3'}
   elif orgs[key]['name']!=name or orgs[key]['region']!=region:
    raise ValueError('Organization ID conflict: '+key)
 s['rules']['org_expansion_v33']='70 historical or contemporary names, fictional recruitment regions and identical baseline capacity/budget; existing contracts and histories preserved; new slots scout on next weekly tick.'
 return s

def apply_real_org_names(s):
 for key,o in s['organizations'].items():
  if key not in ORG_LABELS:continue
  o['name']=ORG_LABELS[key]
  o['real_name']=True
  o['source_url']=ORG_EXTRA_SOURCES.get(key,ORG_REGION_SOURCES[o['region']])
  o['simulated_affiliation']=True
 s['rules']['organization_labels']='Real esports organization names used in fictional regional recruitment slots; historical participation does not imply current Fortnite operations, affiliation, endorsement, or actual salary. Existing organization IDs and contracts preserved; historical display names relabeled.'
 return s

def load(data,browser=False,progress=None):
 global state,_period_cache
 _period_cache=None
 s=json.loads(data) if isinstance(data,str) else data
 assert s['version']=='0.5'
 def audit(stage):
  if progress is None:return engine.validate(s)
  progress(stage+'：照合開始')
  return engine.validate(s,progress=lambda i,n:progress(stage+'：W'+str(i)+' / '+str(n)+'週'))
 audit('保存内容の検証 1/2');ai.validate_careers(s)
 if progress:progress('選手・大会ルールの移行中…')
 s=expand_roster(s);s=apply_real_org_names(s);s=expand_orgs(s);s=engine.prepare_extra(s);s=engine.dv.prepare(s,engine.rating);s=engine.prepare_victory(s);s=daily_engine.prepare(s)
 audit('保存内容の検証 2/2')
 if progress:progress('選手・キャリア情報を検証中…')
 ai.validate_careers(s);daily_engine.validate(s);autonomous.validate(s);career_mode.validate(s);state=s;_week_summary_cache.clear()
 if progress:progress('表示データを準備中…')
 return page_view('base') if browser=='paged' else summary(browser=browser)
def initial(browser=False):return load(Path('initial.json').read_text(encoding='utf-8'),browser=browser)
def json_archive_default(value):
 if isinstance(value,ArchivedWeek):return value.materialize()
 raise TypeError(type(value).__name__)
def dump():return json.dumps(state,ensure_ascii=False,separators=(',',':'),default=json_archive_default)
# Keep the same gzip + base64 JSON wire format (also readable by older releases).
# Level 3 balances compression ratio and interactive save cost. Coalesce small
# writes in a bounded buffer, not one enormous JSON string.
SAVE_GZIP_LEVEL=3
SAVE_BUFFER=65536
def pack(obj):
 out=io.BytesIO()
 with gzip.GzipFile(fileobj=out,mode='wb',compresslevel=SAVE_GZIP_LEVEL,mtime=0) as stream:
  buf=bytearray()
  def emit(data):
   if len(buf)+len(data)>=SAVE_BUFFER:
    if buf:stream.write(buf);buf.clear()
    if len(data)>=SAVE_BUFFER:stream.write(data);return
   buf.extend(data)
  # Reuse one encoder for the thousands of small batches; preserve exact UTF-8.
  encoder=json.JSONEncoder(ensure_ascii=False,separators=(',',':'))
  def encode(value):return encoder.encode(value).encode('utf-8')
  def write(value):
   if isinstance(value,dict):
    emit(b'{')
    for index,(key,item) in enumerate(value.items()):
     if index:emit(b',')
     emit(encode(key if isinstance(key,str) else str(key)));emit(b':');write(item)
    emit(b'}')
   elif isinstance(value,list):
    emit(b'[')
    # Event records can contain huge arrays even when the enclosing list is short.
    if any(isinstance(item,dict) and ('entrants' in item or 'results' in item or 'rounds' in item or 'events' in item) for item in value):
     for index,item in enumerate(value):
      if index:emit(b',')
      write(item)
    else:
     for offset in range(0,len(value),64):
      if offset:emit(b',')
      emit(encode(value[offset:offset+64])[1:-1])
    emit(b']')
   else:emit(encode(value))
  write(obj)
  if buf:stream.write(buf)
 return base64.b64encode(out.getbuffer()).decode('ascii')
def repack_blob(blob):
 # Recompress a single previously validated week WITHOUT parsing its JSON,
 # retaining the exact original UTF-8 bytes. gzip verifies CRC at EOF.
 # Empty return means keep the existing immutable record. Never increase size.
 raw=base64.b64decode(blob,validate=True)
 if len(raw)<18 or raw[:3]!=b'\x1f\x8b\x08':raise ValueError('Invalid gzip save')
 if raw[8]!=4:return '' # Our level-1 legacy gzip has XFL=4; level 3 has XFL=0.
 out=io.BytesIO()
 with gzip.GzipFile(fileobj=io.BytesIO(raw),mode='rb') as source:
  with gzip.GzipFile(fileobj=out,mode='wb',compresslevel=SAVE_GZIP_LEVEL,mtime=0) as dest:
   while True:
    chunk=source.read(SAVE_BUFFER)
    if not chunk:break
    dest.write(chunk)
 if out.tell()>=len(raw):return ''
 candidate=base64.b64encode(out.getbuffer()).decode('ascii')
 return candidate if len(candidate)<len(blob) else ''
def unpack(blob):
 # Keep decompression buffers local. Release decoded gzip bytes before JSON parsing.
 with gzip.GzipFile(fileobj=io.BytesIO(base64.b64decode(blob)),mode='rb') as stream:
  text=io.TextIOWrapper(stream,encoding='utf-8').read()
 return json.loads(text)

class ArchivedWeek(Mapping):
 """Immutable completed week, losslessly compressed in RAM, never caches decoded rows.
    Metadata is tiny; the event list is materialized only for the caller's current week.
    Not a new disk format: the original V19/V20 week blob is retained verbatim."""
 __slots__=('blob','meta','event_count')
 def __init__(self,blob,decoded=None):
  week=unpack(blob) if decoded is None else decoded
  assert isinstance(week,dict) and isinstance(week['events'],list)
  self.blob=blob;self.meta={k:v for k,v in week.items() if k!='events'};self.event_count=len(week['events'])
 def materialize(self):return unpack(self.blob)
 def __getitem__(self,key):
  if key=='events':return self.materialize()['events']
  return self.meta[key]
 def __iter__(self):return iter((*self.meta,'events'))
 def __len__(self):return len(self.meta)+1
 def __deepcopy__(self,memo):return self
 def __eq__(self,other):
  if self is other:return True
  if isinstance(other,ArchivedWeek) and self.blob==other.blob:return True
  if isinstance(other,Mapping):return self.materialize()==(other.materialize() if isinstance(other,ArchivedWeek) else dict(other))
  return NotImplemented

def archive_week(week):
 if isinstance(week,ArchivedWeek):return week
 return ArchivedWeek(pack(week),week)

def compact_history(s):
 # Keep the latest week mutable for ongoing rounds and next-week AI.
 for i in range(len(s['weeks'])-1):
  if not isinstance(s['weeks'][i],ArchivedWeek):s['weeks'][i]=archive_week(s['weeks'][i])
def event_count(w):return w.event_count if isinstance(w,ArchivedWeek) else len(w['events'])
def event_weeks(event_id):
 # Avoid decoding every historic week to retrieve a known tournament.
 try:
  i=int(event_id.split('-',1)[0][1:])-1
  if event_id.startswith('W') and 0<=i<len(state['weeks']):return (state['weeks'][i],)
 except (ValueError,AttributeError):pass
 return state['weeks']

def save_info():
 return dict(week=state['week'],day_offset=state.get('day_offset',0),total=sum(p['total'] for p in state['players']),event_count=sum(event_count(w) for w in state['weeks']))
def save_core():return pack({k:v for k,v in state.items() if k!='weeks'})
def save_week(i):
 w=state['weeks'][i];return w.blob if isinstance(w,ArchivedWeek) else pack(w)
def restore_begin(blob):
 global restoring
 restoring=unpack(blob);restoring['weeks']=[]
def restore_week(blob,archived=False):
 restoring['weeks'].append(ArchivedWeek(blob) if archived else unpack(blob))
def restore_finish(browser=False,progress=None):
 global restoring
 try:
  if progress is None:return load(restoring,browser=browser)
  return load(restoring,browser=browser,progress=progress)
 finally:restoring=None

def decode_recovery_archive(archive):
 # Portable decoder for the read-only backup. No writes or state changes.
 if isinstance(archive,str):archive=json.loads(archive)
 if archive.get('format')!='fws-indexeddb-backup-v1':raise ValueError('Unknown backup format')
 records=dict(archive['records'])
 if records.get('current_v20'):
  revision=records['current_v20']['revision'];meta=records['v20-manifest-'+revision]
  assert meta['version']==20 and meta['revision']==revision and len(meta['weekKeys'])==meta['count']
  s=unpack(meta['core']);s['weeks']=[unpack(records[k]) for k in meta['weekKeys']]
  return s
 meta=records.get('current_v19')
 if meta:
  assert meta['version']==19 and isinstance(meta['count'],int) and meta['count']>=0
  s=unpack(meta['core']);s['weeks']=[unpack(records['v19-week-'+str(i)]) for i in range(meta['count'])]
  return s
 if records.get('current'):return json.loads(records['current'])
 raise ValueError('No saved game in backup')

def restore_raw():
 # Read-only export of an assembled save, even when its totals fail validation.
 try:return json.dumps(restoring,ensure_ascii=False,separators=(',',':'),default=json_archive_default)
 finally:clear_restoring()
def clear_restoring():
 global restoring
 restoring=None
def recover_candidate(s,commit=False,browser=False):
 # Only rebuild derived player aggregates after the full event ledger passes validation.
 # Never invent missing matches, repair a broken event, or overwrite a save automatically.
 assert s['version']=='0.5'
 report=engine.validate(s,repair_aggregates=True)
 ai.validate_careers(s)
 daily_engine.validate(s)
 autonomous.validate(s)
 engine.validate(s)
 if commit:return load(s,browser=browser)
 return dict(report=report['repair'],week=s['week'],event_count=report['events'],day_offset=s.get('day_offset',0))
def restore_recovery(commit=False,browser=False):
 try:return recover_candidate(restoring,commit,browser)
 finally:clear_restoring()

def player(p):
 c=p['career'];return dict(id=p['id'],name=p['name'],home=p['home'],joined_week=p.get('joined_week',1),division=p.get('division',3),regional_divisions=p.get('regional_divisions',{}),total=p['total'],overseas=p['overseas'],lan=p['lan'],weekly=p['weekly'],rating=round(ai.rating(p),2),role=c['role'],org=c['org'],duo=p['duo_id'],last=p['weekly'][-1] if p['weekly'] else 0,salary=c['salary'],salary_total=c['salary_total'],wins=p['wins'],vr=p['vr'],events_played=p['events_played'],duo_changes=c['duo_changes'],org_changes=c['org_changes'])
# Fictional game calendar. Each simulation week runs Wednesday through Tuesday.
from datetime import date,timedelta
CALENDAR_EPOCH=date(2026,4,1)
def week_date(week,offset=0):
 return (CALENDAR_EPOCH+timedelta(days=7*(week-1)+offset)).isoformat()
def date_patterns():
 return {
 'victory_br':[[0,'予選・決勝']],
 'victory_reload':[[1,'予選・決勝']],
 'victory_duo_reload':[[1,'予選・決勝']],
 'cash':[[2,'予選・決勝']],
 'cash_duos':[[1,'予選'],[2,'決勝']],
 'cash_trios':[[1,'予選'],[2,'決勝']],
 'cash_squads':[[1,'予選'],[2,'決勝']],
 'division1':[[3,'予選 Day 1'],[4,'予選 Day 2'],[5,'決勝']],
 'division2':[[3,'Day 1'],[4,'Day 2']],
 'division3':[[3,'Day 1'],[4,'Day 2']],
 'division4':[[3,'Day 1'],[4,'Day 2']],
 'division5':[[3,'Day 1'],[4,'Day 2']],
 'division_legacy':[[3,'順位決定戦']],
 'practice':[[3,'予選'],[4,'決勝']],
 'performance':[[6,'予選・決勝']],
 'major':[[2,'Play-In Day 1'],[3,'Play-In Day 2'],[4,'Heats'],[5,'LCQ・Last Chance・決勝 Day 1'],[6,'決勝 Day 2']],
 'reload':[[2,'予選'],[3,'決勝']],
 'world':[[4,'決勝 Day 1'],[5,'決勝 Day 2']],
 **{k:[[v[6],'予選・決勝']] for k,v in engine.MORE_CUPS.items()},
 **{k:[[v[6],'順位決定戦' if not v[2] else '予選・決勝']] for k,v in engine.PLATFORM_CUPS.items()},
 'reload_elite':[[1,'予選・決勝']], 'reload_world':[[6,'世界決勝']]
 }
def event_dates(week,kind,division_start=1):
 key='division_legacy' if kind.startswith('division') and week<division_start else kind
 return [{'date':week_date(week,offset),'stage':stage} for offset,stage in date_patterns()[key]]

def calendar_rules(s):
 # The engine uses 12-week seasons. Major/Reload/LAN dates are fixed in advance().
 schedule={k:list(s['rules']['calendar'][k]) for k in ('victory_br','victory_reload','victory_duo_reload','cash')}
 schedule.update(major=[4,8],reload=[10],world=[12]);schedule.update(engine.extra_schedule());schedule.update(division4=list(engine.DIV_WEEKS),division5=list(engine.DIV_WEEKS))
 schedule.update({k:list(v[3]) for k,v in engine.TEAM_CASH.items()})
 schedule.update({k:list(v[5]) for k,v in engine.MORE_CUPS.items()})
 schedule.update(reload_elite=list(engine.ELITE_WEEKS),reload_world=[12])
 schedule.update({k:list(v[5]) for k,v in engine.PLATFORM_CUPS.items()})
 legacy_schedule={k:list(ws) for k,ws in schedule.items()}
 for k in engine.WEEKLY_KINDS:schedule[k]=list(range(1,13))
 tables={'cash':engine.cash,'major':engine.major,'reload':engine.reload,'world':{'LAN':engine.world}}
 pools={k:{r:sum(v)*(2 if k in ('major','world') else 1) for r,v in table.items()} for k,table in tables.items()}
 new_caps=engine.victory_caps(s);legacy_victory_pools={}
 for k in engine.MORE_CUPS:
  new_caps[k]=dict(engine.MORE_CAPS[k]);pools[k]={r:engine.more_pool(k,r) for r in REGIONS}
 for k in engine.PLATFORM_CUPS:
  new_caps[k]=dict(engine.PLATFORM_CAPS.get(k,{}));pools[k]={r:engine.platform_pool(k,r) for r in REGIONS}
 new_caps['reload_elite']={r:20 for r in REGIONS};new_caps['reload_world']={'LAN':40}
 pools['reload_elite']={r:2*sum(engine.ELITE_PRIZES[r]) for r in REGIONS};pools['reload_world']={'LAN':2*sum(engine.ELITE_WORLD_PRIZES)}
 for k,(size,limit,paid,_) in engine.TEAM_CASH.items():
  new_caps[k]={r:limit for r in REGIONS}
  pools[k]={r:size*sum(engine.TEAM_CASH_PRIZES[k][r]) for r in REGIONS}
 for k,cap,n in [('victory_br',100,1),('victory_reload',40,1),('victory_duo_reload',20,2)]:
  pools[k]={r:300*n*((new_caps[k][r]+cap-1)//cap) for r in REGIONS}
  legacy_victory_pools[k]={r:300*n*((engine.CAPS[k][r]+cap-1)//cap) for r in REGIONS}
 pools.update({k:{r:0 for r in REGIONS} for k in ('division1','division2','division3')})
 pools['division1']={r:sum(engine.dv.TEAM_PRIZES[r]) for r in REGIONS}
 pools.update({k:{r:0 for r in ('EU','NAC')} for k in ('division4','division5')})
 pools['practice']={r:2*sum(engine.practice[r]) for r in REGIONS};pools['performance']={r:4800 for r in REGIONS}
 new_caps['performance']={r:26 for r in REGIONS}
 boosted_pools={}
 for k in sorted(engine.BOOST_CASH):
  size=1 if k=='cash' else engine.TEAM_CASH[k][0] if k in engine.TEAM_CASH else engine.MORE_CUPS[k][0] if k in engine.MORE_CUPS else engine.PLATFORM_CUPS[k][0]
  boosted_pools[k]={r:size*sum(engine.event_prizes(k,s['prize_each_tables'][k][r],True)) for r in REGIONS}
 boosted_pools['victory_squad_br']={r:pools['victory_squad_br'][r]*2 for r in REGIONS}
 return dict(prize_boost_start_week=s['prize_boost_start_week'],boosted_pools=boosted_pools,final100_start_week=s['final100_start_week'],final100_caps=engine.FINAL_100,weekly_cups_start_week=s['weekly_cups_start_week'],legacy_schedule=legacy_schedule,platform_start_week=s['platform_start_week'],platform_cups={k:dict(size=v[0],lobby=v[1],qual_matches=v[2],final_matches=v[3],vr_prize=v[4],mode=v[7],source=engine.PLATFORM_SOURCES[k]) for k,v in engine.PLATFORM_CUPS.items()},elite_start_week=s['elite_start_week'],elite_quotas=engine.ELITE_QUOTAS,elite_slots=len(s['elite_slots']),elite_cups={'reload_elite':{'size':2,'mode':'Reload','source':engine.ELITE_SOURCES['reload_elite']},'reload_world':{'size':2,'mode':'Reload','source':engine.ELITE_SOURCES['reload_world']}},more_cups_start_week=s['more_cups_start_week'],more_cups={k:dict(size=v[0],lobby=v[1],qual_matches=v[2],final_matches=v[3],vr_prize=v[4],mode=v[7],source=engine.CUP_SOURCES[k]) for k,v in engine.MORE_CUPS.items()},epoch=CALENDAR_EPOCH.isoformat(),date_patterns=date_patterns(),schedule=schedule,pools=pools,qualifier_caps=new_caps,legacy_qualifier_caps=engine.CAPS,legacy_victory_pools=legacy_victory_pools,victory_v14_start=s['victory_v14_start'],victory_lobbies=engine.VICTORY_LOBBIES,world_quotas=engine.QUOTAS,season_weeks=12,extra_start_week=s['extra_start_week'],extra_kinds=engine.EXTRA_KINDS+engine.dv.NEW_KINDS,division_v12_start=s['division_v12_start'],division_relegation_start_week=s['division_relegation_start_week'],tactics_start_week=s['tactics_start_week'],autonomy_start_week=s['autonomy_start_week'],entry_policy_start_week=s['entry_policy_start_week'],unlimited_travel_start_week=s['unlimited_travel_start_week'],team_cash_start_week=s['team_cash_start_week'],team_cash_kinds=list(engine.TEAM_CASH),team_cash_paid={k:v[2] for k,v in engine.TEAM_CASH.items()})

def travel_summary(s):
 # Count unique foreign regions in each completed/open tournament series for the latest simulated week.
 homes={p['id']:p['home'] for p in s['players']};regions=collections.defaultdict(set)
 events=(s['weeks'][-1]['events'] if s['weeks'] else [])+s.get('daily_pending',[])
 for e in events:
  if e['region']=='LAN' or e['kind'] in ('major','reload'):continue
  kind='division' if e['kind'].startswith('division') else e['kind']
  for team in e['entrants']:
   for i in team:
    if homes[i]!=e['region']:regions[kind,i].add(e['region'])
 return dict(multi_region_players=len({i for (k,i),rs in regions.items() if len(rs)>=2}),max_foreign_regions=max(map(len,regions.values()),default=0))

def summary(browser=False):
 s=state;ps=s['players'];r=sorted(((browser_player(p) if browser else player(p)) for p in ps),key=lambda p:(-p['total'],p['id']));names={p['id']:p['name'] for p in ps};weeks=[];old=0;region={k:0 for k in REGIONS};types=collections.Counter();events=[]
 for p in ps:region[p['home']]+=p['total'];types.update(p['by_event'])
 for w in s['weeks']:
  # Completed older weeks are shared by identity across transactional advances.
  # The current week can gain results, so do not cache it.
  cached=_week_summary_cache.get(w['week'])
  if cached is not None and cached[0] is w and w is not s['weeks'][-1]:
   pool,compact=cached[1:]
  else:
   # ArchivedWeek['events'] decompresses the week. Materialize only once.
   rows=w['events']
   pool=sum(e['pool'] for e in rows)
   compact=[dict(week=w['week'],sessions=event_dates(w['week'],e['kind'],s['division_v12_start']),id=e['id'],kind=e['kind'],region=e['region'],pool=e['pool'],entrants=len(e['entrants']),finalists=len(e['results']),qualifier_cap=e.get('qualifier_cap'),paid_players=sum(len(x['players']) for x in e['results'] if x['prize_each']>0),winner=[names[i] for i in e['results'][0]['players']],prize=e['results'][0]['prize_each']) for e in rows]
   del rows
   if w is not s['weeks'][-1]:_week_summary_cache[w['week']]=(w,pool,compact)
  old+=pool;weeks.append({'week':w['week'],'start_date':week_date(w['week']),'end_date':week_date(w['week'],6),'pool':pool,'total':old})
  events.extend(compact)
 for e in s.get('daily_pending',[]):
  events.append(dict(week=s['week'],sessions=event_dates(s['week'],e['kind'],s['division_v12_start']),id=e['id'],kind=e['kind'],region=e['region'],pool=0,entrants=len(e['entrants']),finalists=0,paid_players=0,winner=[],prize=0,in_progress=True,last_offset=e['last_offset']))
 d=s.get('day_offset',0);completed=s['week']-int(d>0);current=week_date(s['week'] if d else s['week']+1,d)
 tactic_totals=collections.Counter()
 for p in ps:tactic_totals.update(p['career'].get('match_tactics',{}))
 return dict(calendar=calendar_rules(s),mixed_team_counts=format_teams.mixed_summary(s),mixed_teams_start_week=s['mixed_teams_start_week'],career_mode=career_mode.summary(s,r),career_difficulties=career_mode.difficulty_options(),career_specialty_focus=career_mode.FOCUS,specialty_counts=dict(collections.Counter(autonomous.specialty(p) for p in ps if 'specialty' in p['career']['autonomy'])),specialty_start_week=s['specialty_start_week'],match_tactics=dict(tactic_totals),autonomy_goals=dict(collections.Counter(p['career']['autonomy']['goal'] for p in ps)),autonomy_actions=dict(collections.Counter(p['career']['autonomy']['history'][-1]['action'] for p in ps if p['career']['autonomy']['history'])),travel=travel_summary(s),team_cash_earners=sum(any(p['by_event'].get(k,0)>0 for k in engine.TEAM_CASH) for p in ps),current_date=current,last_completed_date=(date.fromisoformat(current)-timedelta(days=1)).isoformat() if s['week'] else None,completed_week=completed,day_offset=d,victory_earners=sum(any(p['by_event'].get(k,0)>0 for k in (*engine.VICTORY_LOBBIES,*(k for k,v in engine.MORE_CUPS.items() if v[4]),*(k for k,v in engine.PLATFORM_CUPS.items() if v[4]))) for p in ps),week=s['week'],season=s['season'],week_in_season=s['week_in_season'],roster=r,total=sum(p['total'] for p in ps),overseas=sum(p['overseas'] for p in ps),earners=sum(p['total']>0 for p in ps),region=region,types=dict(types),weeks=weeks,events=events,news=s['news'][-700:],editorial=s.get('editorial',[]),newsCounts=dict(collections.Counter(n['kind'] for n in s['news'])),orgs=s['organizations'],eventCount=sum(event_count(w) for w in s['weeks']))

# Page-scoped browser read model. The legacy summary and save formats remain intact.
def names_for(ids):
 wanted=set(ids)
 return {p['id']:p['name'] for p in state['players'] if p['id'] in wanted}

def page_base():
 s=state;d=s.get('day_offset',0);completed=s['week']-int(d>0)
 current=week_date(s['week'] if d else s['week']+1,d)
 return dict(paged=True,rosterCount=len(s['players']),week=s['week'],season=s['season'],week_in_season=s['week_in_season'],current_date=current,completed_week=completed,day_offset=d,eventCount=sum(event_count(w) for w in s['weeks']))

def scoped_events(first,last):
 s=state;names={p['id']:p['name'] for p in s['players']};events=[]
 for i in range(max(1,first),min(last,s['week'])+1):
  w=s['weeks'][i-1]
  for e in w['events']:
   events.append(dict(week=i,sessions=event_dates(i,e['kind'],s['division_v12_start']),id=e['id'],kind=e['kind'],region=e['region'],pool=e['pool'],entrants=len(e['entrants']),finalists=len(e['results']),qualifier_cap=e.get('qualifier_cap'),paid_players=sum(len(x['players']) for x in e['results'] if x['prize_each']>0),winner=[names[j] for j in e['results'][0]['players']],prize=e['results'][0]['prize_each']))
  # The loop only retains the compact rows for each selected week.
 if first<=s['week']<=last:
  for e in s.get('daily_pending',[]):
   events.append(dict(week=s['week'],sessions=event_dates(s['week'],e['kind'],s['division_v12_start']),id=e['id'],kind=e['kind'],region=e['region'],pool=0,entrants=len(e['entrants']),finalists=0,paid_players=0,winner=[],prize=0,in_progress=True,last_offset=e['last_offset']))
 return events

def scoped_news(s):
 rows=[dict(n,newsDate=week_date(n['week']),seq=i) for i,n in enumerate(s['news'][-700:])]
 rows.extend(dict(n,newsDate=n['date'],seq=10000+i) for i,n in enumerate(s.get('editorial',[])))
 return sorted(rows,key=lambda n:(n['newsDate'],n['seq']),reverse=True)

def page_overview():
 # Weekly prize totals are derived from the validated player ledger.
 # No historical event decompression or whole-roster transfer is needed.
 s=state;ps=s['players'];r=[browser_player(p) for p in sorted(ps,key=lambda p:(-p['total'],p['id']))[:10]]
 region={k:0 for k in REGIONS};types=collections.Counter();tactic_totals=collections.Counter()
 pools=[0]*s['week']
 for p in ps:
  region[p['home']]+=p['total'];types.update(p['by_event']);tactic_totals.update(p['career'].get('match_tactics',{}))
  for i,v in enumerate(p['weekly']):pools[i]+=v
 weeks=[];old=0
 for i,pool in enumerate(pools,1):
  old+=pool;weeks.append(dict(week=i,start_date=week_date(i),end_date=week_date(i,6),pool=pool,total=old))
 rows=scoped_news(s)
 recent=[n for n in rows if n.get('title')][:4]+[n for n in rows if not n.get('title')][:3]
 return dict(mixed_team_counts=format_teams.mixed_summary(s),mixed_teams_start_week=s['mixed_teams_start_week'],specialty_counts=dict(collections.Counter(autonomous.specialty(p) for p in ps if 'specialty' in p['career']['autonomy'])),specialty_start_week=s['specialty_start_week'],match_tactics=dict(tactic_totals),autonomy_goals=dict(collections.Counter(p['career']['autonomy']['goal'] for p in ps)),autonomy_actions=dict(collections.Counter(p['career']['autonomy']['history'][-1]['action'] for p in ps if p['career']['autonomy']['history'])),travel=travel_summary(s),team_cash_earners=sum(any(p['by_event'].get(k,0)>0 for k in engine.TEAM_CASH) for p in ps),victory_earners=sum(any(p['by_event'].get(k,0)>0 for k in (*engine.VICTORY_LOBBIES,*(k for k,v in engine.MORE_CUPS.items() if v[4]),*(k for k,v in engine.PLATFORM_CUPS.items() if v[4]))) for p in ps),roster=r,total=sum(p['total'] for p in ps),overseas=sum(p['overseas'] for p in ps),earners=sum(p['total']>0 for p in ps),region=region,types=dict(types),weeks=weeks,newsEntries=recent,newsCounts=dict(collections.Counter(n['kind'] for n in s['news'])),names=names_for(i for n in recent for i in n.get('players',[])))

# Bounded read-only ledger: at most one season (12 weeks), no raw rows retained.
_period_cache=None
def period_ledger(first,last):
 global _period_cache
 key=(first,last,state['week'],state.get('day_offset',0),len(state['players']))
 if _period_cache is not None and _period_cache[0] is state and _period_cache[1]==key:return _period_cache[2]
 homes={p['id']:p['home'] for p in state['players']}
 weeks={}
 for i in range(first,last+1):
  totals=collections.Counter();away=collections.Counter();lan=collections.Counter()
  for event in state['weeks'][i-1]['events']:
   r=event['region']
   for row in event['results']:
    prize=row['prize_each']
    if not prize:continue
    for pid in row['players']:
     totals[pid]+=prize
     if r=='LAN':lan[pid]+=prize
     elif r in REGIONS and homes[pid]!=r:away[pid]+=prize
  weeks[i]=(totals,away,lan)
 _period_cache=(state,key,weeks)
 return weeks

def period_ranking(arg):
 s=state;mode=arg.get('mode','week');metric=arg.get('metric','overseas')
 if mode not in ('week','season') or metric not in ('total','overseas','lan'):raise ValueError('invalid period ranking')
 max_period=s['week'] if mode=='week' else (s['week']+11)//12
 period=max(1,min(max(1,max_period),int(arg.get('period') or max_period or 1)))
 first=period if mode=='week' else (period-1)*12+1
 last=min(s['week'],first+(11 if mode=='season' else 0))
 weeks=period_ledger(first,last)
 totals=[collections.Counter() for _ in range(3)]
 for counters in weeks.values():
  for total,counter in zip(totals,counters):total.update(counter)
 home=arg.get('home','ALL');q=str(arg.get('query') or '').strip().lower()[:200]
 players=[p for p in s['players'] if p.get('joined_week',1)<=max(1,last) and (home=='ALL' or p['home']==home) and (q in p['name'].lower() or q in p['id'].lower())]
 ids={p['id'] for p in players}
 sort_index=('total','overseas','lan').index(metric)
 players.sort(key=lambda p:(-totals[sort_index][p['id']],p['id']))
 count=len(players);page=max(0,min(int(arg.get('page',0)),max(0,(count-1)//50)))
 rows=[dict(id=p['id'],name=p['name'],home=p['home'],total=totals[0][p['id']],overseas=totals[1][p['id']],lan=totals[2][p['id']]) for p in players[page*50:page*50+50]]
 trend=[dict(week=i,date=week_date(i),total=sum(v for pid,v in cs[0].items() if pid in ids),overseas=sum(v for pid,v in cs[1].items() if pid in ids),lan=sum(v for pid,v in cs[2].items() if pid in ids)) for i,cs in weeks.items()]
 return dict(mode=mode,metric=metric,period=period,max_period=max_period,first=first,last=last,page=page,count=count,rows=rows,trend=trend,partial=bool(s.get('day_offset') and last==s['week']),sums={k:sum(x[k] for x in trend) for k in ('total','overseas','lan')})

def profile_away_weeks(pid,season=None):
 maximum=max(1,(state['week']+11)//12);season=max(1,min(maximum,int(season or maximum)))
 first=(season-1)*12+1;last=min(state['week'],season*12)
 return dict(season=season,max_season=maximum,rows=[dict(week=i,date=week_date(i),total=cs[0][pid],overseas=cs[1][pid],lan=cs[2][pid]) for i,cs in period_ledger(first,last).items()],partial=bool(state.get('day_offset') and last==state['week']))

def page_view(section,options=None):
 options=options or {};s=state;ps=s['players'];base=page_base()
 if section=='base':return base
 if section=='overview':return dict(base,**page_overview(),orgs=s['organizations'])
 if section=='ranking':
  region=options.get('region','ALL');query=str(options.get('query','')).lower();sort=options.get('sort','total')
  if sort not in ('total','overseas','last','rating','lan'):raise ValueError('invalid ranking sort')
  def value(p):
   if sort=='last':return p['weekly'][-1] if p['weekly'] else 0
   if sort=='rating':return round(ai.rating(p),2)
   return p[sort]
  matches=sorted((p for p in ps if (region=='ALL' or p['home']==region) and query in p['name'].lower()),key=lambda p:(-value(p),p['id']))
  count=len(matches);page=max(0,min(int(options.get('page',0)),max(0,(count-1)//50)))
  return dict(base,roster=[browser_player(p) for p in matches[page*50:page*50+50]],rankingCount=count,rankingPage=page,orgs=s['organizations'])
 if section=='career':
  own=career_mode.active_id(s)
  roster=[{'id':p['id'],'rating':round(ai.rating(p),2) if p['id']==own else 0} for p in sorted(ps,key=lambda p:(-p['total'],p['id']))] if own else []
  c=career_mode.summary(s,roster)
  return dict(base,career_mode=c,career_difficulties=career_mode.difficulty_options(),career_specialty_focus=career_mode.FOCUS,orgs=s['organizations'],names=names_for([c['duo']] if c and c['duo'] else []))
 if section in ('results','live','calendar'):
  if section=='calendar':
   first=max(1,int(options.get('first',s['week'] or 1)));last=max(first,min(first+6,int(options.get('last',first))))
   return dict(base,calendar=calendar_rules(s),events=scoped_events(first,last))
  weeks=[dict(week=i,start_date=week_date(i),end_date=week_date(i,6)) for i in range(1,s['week']+1)]
  week=max(0,min(s['week'],int(options.get('week') or s['week'])))
  return dict(base,weeks=weeks,events=scoped_events(week,week))
 if section=='news':
  kind=options.get('filter','ALL')
  rows=[n for n in scoped_news(s) if kind=='ALL' or (bool(n.get('title')) if kind=='EDITORIAL' else n['kind']==kind)]
  count=len(rows);page=max(0,min(int(options.get('page',0)),max(0,(count-1)//20)));rows=rows[page*20:page*20+20]
  return dict(base,newsEntries=rows,newsCount=count,newsPage=page,orgs=s['organizations'],names=names_for(i for n in rows for i in n.get('players',[])))
 if section=='teams':
  return dict(base,orgs=s['organizations'],roster=[browser_player(p) for p in sorted((p for p in ps if p['career']['org']),key=lambda p:(-p['total'],p['id']))])
 if section=='save':return base
 raise ValueError('unknown page')

def page_detail(op,arg):
 if op=='player':
  result=detail(arg);ids={result.get('duo')}
  for team in result.get('format_teams',[]):ids.update(m['id'] for m in team['members'])
 elif op=='event':
  result=event(arg);ids={i for rows in result['rounds'].values() for row in rows for i in row['players']}
 elif op=='replay':
  result=replay(arg);ids={i for row in result['rows'] for i in row['players']}
 else:raise ValueError('unknown detail')
 result['_names']=names_for(ids);result['_orgs']=state['organizations'] if op=='player' else {}
 return result

def page_dispatch(req):
 op=req['op'];arg=req.get('arg')
 if op=='page':return page_view(arg['section'],arg.get('options'))
 if op in ('player','event','replay'):return page_detail(op,arg)
 if op=='reset':return initial(browser='paged')
 if op=='import':return load(arg,browser='paged')
 return browser_view(dispatch(op,arg))

# Browser overview requires only the fields used by ranking, teams and name lookup.
# Detailed player endpoint, Python API and exported saves retain all fields.
BROWSER_PLAYER_FIELDS=('id','name','home','total','overseas','lan','last','rating','org','salary')
def browser_player(p):
 c=p['career'];return dict(id=p['id'],name=p['name'],home=p['home'],total=p['total'],overseas=p['overseas'],lan=p['lan'],last=p['weekly'][-1] if p['weekly'] else 0,rating=round(ai.rating(p),2),org=c['org'],salary=c['salary'])
def browser_view(result):
 if not isinstance(result,dict) or 'roster' not in result:return result
 return dict(result,roster=[{k:p[k] for k in BROWSER_PLAYER_FIELDS} for p in result['roster']])
def detail(id):
 p=next(p for p in state['players'] if p['id']==id);hist=[]
 for w in reversed(state['weeks']):
  for e in reversed(w['events']):
   match=next((x for x in e['results'] if id in x['players']),None)
   if match:hist.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=match['rank'],prize=match['prize_each'],vr=match['vr'],kills=match['kills'],points=match['points']))
   elif any(id in t for t in e['entrants']):hist.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=None,prize=0,vr=0,kills=0,points=0))
   if len(hist)>=200:break
  if len(hist)>=200:break
 return dict(**player(p),retire_week=p.get('retire_week'),retired=career_mode.retired(p,state['week']),career_difficulty=p.get('career_difficulty'),career=p['career'],abilities=p['abilities'],by_event=p['by_event'],by_region=p['by_region'],history=list(reversed(hist)),format_teams=format_teams.detail(state,p),format_teams_start_week=state.get('format_teams_start_week'),format_team_changes=[x for x in state.get('format_team_changes',[]) if id in x['members']])
def profile_section(arg):
 # Only history may expand an ArchivedWeek. All other sections use player state.
 pid=arg['id'];section=arg.get('section','base')
 p=next(p for p in state['players'] if p['id']==pid);c=p['career']
 if section=='base':
  result={k:v for k,v in player(p).items() if k!='weekly'}
  result.update(retire_week=p.get('retire_week'),retired=career_mode.retired(p,state['week']),abilities=p['abilities'],
   career={k:c[k] for k in ('fatigue','morale')},duo_name=names_for([p['duo_id']]).get(p['duo_id']),
   org_name=state['organizations'].get(c['org'],{}).get('name'),division_misses=p.get('division_misses',0),division_last_change=p.get('division_last_change',{}))
  return result
 if section=='away_weeks':return profile_away_weeks(pid,arg.get('cursor'))
 if section=='graphs':return dict(weekly=p['weekly'],rating_history=c['rating_history'],joined_week=p.get('joined_week',1))
 if section=='teams':return dict(duo=p['duo_id'],duo_name=names_for([p['duo_id']]).get(p['duo_id']),format_teams=format_teams.detail(state,p),format_teams_start_week=state.get('format_teams_start_week'))
 if section=='ai':return dict(autonomy=c.get('autonomy'),sim_platform=c.get('sim_platform'))
 if section=='tactics':return dict(match_tactics=c.get('match_tactics',{}))
 if section=='prizes':return dict(by_event=p['by_event'],by_region=p['by_region'],overseas=p['overseas'],lan=p['lan'])
 if section!='history':raise ValueError('unknown profile section')
 # Cursor points to the next event, not to an offset requiring a rescan.
 # Keep at most one week's expanded records in memory; retain the old 200 limit.
 cursor=arg.get('cursor')
 wi,offset,count=(len(state['weeks'])-1,0,0) if cursor is None else cursor
 if not all(type(x) is int for x in (wi,offset,count)) or not -1<=wi<len(state['weeks']) or offset<0 or not 0<=count<=200:raise ValueError('invalid history cursor')
 rows=[]
 while wi>=0 and len(rows)<50 and count<200:
  w=state['weeks'][wi];events=w['events']
  while offset<len(events) and len(rows)<50 and count<200:
   e=events[-1-offset];offset+=1
   match=next((x for x in e['results'] if pid in x['players']),None)
   if match:rows.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=match['rank'],prize=match['prize_each'],vr=match['vr'],kills=match['kills'],points=match['points']))
   elif any(pid in team for team in e['entrants']):rows.append(dict(week=w['week'],kind=e['kind'],region=e['region'],rank=None,prize=0,vr=0,kills=0,points=0))
   else:continue
   count+=1
  if offset>=len(events):wi-=1;offset=0
  del events
 return dict(rows=rows,cursor=[wi,offset,count] if wi>=0 and count<200 else None)
def day_rows(rs,first,last):
 out=[]
 for x in rs:
  ms=[m for m in x['matches'] if first<=m[0]<=last]
  if not ms:continue
  row=dict(players=x['players'],points=sum(m[4] for m in ms),kills=sum(m[3] for m in ms),vr=sum(m[2]==1 for m in ms),placement_sum=sum(m[2] for m in ms))
  if 'tactics' in x:row['tactics']=''.join(c for m,c in zip(x['matches'],x['tactics']) if first<=m[0]<=last)
  out.append(row)
 out.sort(key=lambda x:(-x['points'],-x['vr'],-x['kills'],x['placement_sum'],x['players']))
 for i,x in enumerate(out,1):x['rank']=i
 return out
def dated_rounds(kind,rd,raw_q=None,raw_f=None):
 # Day tables use only matches already played; payout stays on the overall final.
 if kind=='major':
  q=raw_q or rd.get('Play-In 累計')
  if q:
   rd['Play-In Day 1']=day_rows(q,1,11);rd['Play-In Day 2']=day_rows(q,12,22)
  if raw_f:
   rd['決勝 Day 1']=day_rows(raw_f,1,6);rd['決勝 Day 2']=day_rows(raw_f,7,12)
 elif kind.startswith('division'):
  q=(raw_q if kind=='division1' else raw_f) or rd.get('予選 累計')
  if q and len(q[0]['matches'])==22:
   rd['Day 1']=day_rows(q,1,11);rd['Day 2']=day_rows(q,12,22)
 elif kind=='world' and raw_f:
  rd['決勝 Day 1']=day_rows(raw_f,1,6);rd['決勝 Day 2']=day_rows(raw_f,7,12)
 return {k:[{a:b for a,b in row.items() if a!='matches'} for row in rs] for k,rs in rd.items()}
def event(id):
 for w in event_weeks(id):
  for e in w['events']:
   if e['id']==id:
    def rows(rs):return [{k:v for k,v in x.items() if k!='matches'} for x in rs]
    out={k:v for k,v in e.items() if k not in ('qualifier','results','stages','entrants')};out['rounds']={'決勝':rows(e['results'])};out['sessions']=event_dates(w['week'],e['kind'],state['division_v12_start'])
    if e['qualifier']:out['rounds']['予選']=rows(e['qualifier'])
    if 'stages' in e:
     for h in e['stages']['heats']:out['rounds']['Heat '+str(h['heat'])]=rows(h['results'])
     out['rounds']['LCQ予選']=rows(e['stages']['lcq']);out['rounds']['Last Chance']=rows(e['stages']['lcl'])
    if e.get('completed_offset') is not None:out['rounds']=dated_rounds(e['kind'],out['rounds'],e['qualifier'],e['results'])
    return out
 for e in state.get('daily_pending',[]):
  if e['id']==id:
   return dict(id=id,kind=e['kind'],region=e['region'],format=e['format'],pool=0,in_progress=True,sessions=event_dates(state['week'],e['kind'],state['division_v12_start']),rounds=dated_rounds(e['kind'],dict(e['rounds'])))
 raise ValueError('大会が見つかりません')
def event_table(arg):
 # Keep the old full event API intact. Read only one event and one selected
 # round. Derived daily rankings still sort the entire selected round before
 # pagination so global ranks and tie breakers are identical.
 eid=arg['id'];raw=None;pending=False
 for w in event_weeks(eid):
  for e in w['events']:
   if e['id']==eid:raw=e;week=w['week'];break
  if raw is not None:break
 if raw is None:
  raw=next((e for e in state.get('daily_pending',[]) if e['id']==eid),None)
  pending=True;week=state['week']
 if raw is None:raise ValueError('大会が見つかりません')
 k=raw['kind'];rounds={};segments={}
 if pending:
  rounds.update(raw['rounds'])
  meta=dict(id=eid,kind=k,region=raw['region'],format=raw['format'],pool=0,in_progress=True)
 else:
  rounds['決勝']=raw['results']
  if raw['qualifier']:rounds['予選']=raw['qualifier']
  if 'stages' in raw:
   st=raw['stages']
   for heat in st['heats']:rounds['Heat '+str(heat['heat'])]=heat['results']
   rounds['LCQ予選']=st['lcq'];rounds['Last Chance']=st['lcl']
  meta=dict(id=eid,kind=k,region=raw['region'],format=raw['format'],pool=raw['pool'],in_progress=False)
 # Match dated_rounds() exactly, including pending rounds and legacy saves.
 if pending or raw.get('completed_offset') is not None:
  if k=='major':
   q='予選' if not pending else 'Play-In 累計'
   if rounds.get(q):
    for i in (1,2):segments['Play-In Day '+str(i)]=(q,1+(i-1)*11,i*11)
   if not pending and raw['results']:
    for i in (1,2):segments['決勝 Day '+str(i)]=('決勝',1+(i-1)*6,i*6)
  elif k.startswith('division'):
   q=('予選' if k=='division1' else '決勝') if not pending else '予選 累計'
   if not rounds.get(q) and '予選 累計' in rounds:q='予選 累計'
   if rounds.get(q) and len(rounds[q][0]['matches'])==22:
    for i in (1,2):segments['Day '+str(i)]=(q,1+(i-1)*11,i*11)
  elif k=='world' and not pending and raw['results']:
   for i in (1,2):segments['決勝 Day '+str(i)]=('決勝',1+(i-1)*6,i*6)
 labels=list(dict.fromkeys([*rounds,*segments]))
 selected=arg.get('round')
 if selected is None:
  stage=arg.get('stage') or ''
  preferred={'予選 Day 1':'Day 1','予選 Day 2':'Day 2','Heats':'Heat 1'}.get(stage,'LCQ予選' if 'LCQ' in stage else stage)
  selected=preferred if preferred in labels else '予選 累計' if '予選 累計' in labels and '予選' in stage else labels[0]
 if selected not in labels:raise ValueError('このラウンドはまだ開催されていません')
 if selected in segments:
  source,first,last=segments[selected];rows=day_rows(rounds[source],first,last)
 else:rows=rounds[selected]
 total=len(rows);query=str(arg.get('query') or '').strip().lower()[:200]
 if query:
  names={p['id']:p['name'].lower() for p in state['players']}
  rows=[r for r in rows if any(query in names.get(i,'') or query in i.lower() for i in r['players'])]
 count=len(rows);page=max(0,min(int(arg.get('page',0)),max(0,(count-1)//50)))
 visible=[{k:v for k,v in r.items() if k!='matches'} for r in rows[page*50:page*50+50]]
 final=rounds.get('決勝',[])
 # Include only displayed players' simulated home regions, not the entire roster.
 visible_ids={i for r in visible for i in r['players']}
 visible_players=[p for p in state['players'] if p['id'] in visible_ids]
 return dict(meta,sessions=event_dates(week,k,state['division_v12_start']),round_labels=labels,round=selected,
  page=page,count=count,total=total,rows=visible,names={p['id']:p['name'] for p in visible_players},homes={p['id']:p['home'] for p in visible_players},
  finalists=len(final),paid_players=sum(len(r['players']) for r in final if r.get('prize_each',0)>0),division_movements=raw.get('division_movements'),division_rules=raw.get('division_rules'))
def replay_race_rules(raw,round_name,segments,pending,team_count):
 # Rule metadata only: never derive a cutoff from the unrevealed final ranks or payouts.
 k=raw['kind'];r=raw['region'];n={'solo':1,'duo':2,'trio':3,'squad':4}[raw['format']]
 meta=dict(mode='points',prizes=[],team_size=n,cutoff=None,cutoff_label='',vr_prize=0,day_only=False)
 if round_name.startswith('Heat '):
  meta.update(mode='heat',cutoff=min(team_count,10 if r in ('EU','NAC') else 18),cutoff_label='ポイント突破枠（VR突破者を除く）');return meta
 if round_name=='Last Chance':
  meta.update(mode='knockout',cutoff_label='1VRで突破');return meta
 if k in ('division2','division3','division4','division5'):
  if raw.get('division_rules') and round_name in ('Day 1','Day 2'):
   meta.update(cutoff=min(team_count,engine.dv.PROMOTION[int(k[-1])]),cutoff_label='当日昇格圏',day_only=True)
  else:meta.update(day_only=True,cutoff_label='日別の昇格判定（Day 1・Day 2を参照）')
  return meta
 if round_name in segments or round_name in ('Play-In Day 1','決勝 Day 1','Day 1','Day 2','Play-In Day 2','決勝 Day 2'):
  meta.update(day_only=True,cutoff_label='日別順位表。大会全体の賞金・突破判定は累計ラウンドを参照');return meta
 if round_name=='LCQ予選':cap=50
 elif round_name in ('予選','予選 累計','Play-In 累計'):
  if k=='major':
   groups=3 if r in ('EU','NAC') else 2;slots=10 if groups==3 else 18
   cap=min(groups*50,max(groups*(5+slots+1),int(team_count*.85)//groups*groups))
   meta['cutoff_label']='Heats進出圏'
  elif k in ('division1','practice'):cap=50
  elif k=='reload':cap=40
  elif k=='performance':cap=raw.get('qualifier_cap',26)
  elif k in engine.TEAM_CASH:cap=engine.TEAM_CASH[k][1]
  else:cap=raw.get('qualifier_cap',engine.CAPS.get(k,{}).get(r,team_count))
 else:cap=None
 if cap is not None:
  meta.update(cutoff=min(team_count,cap),cutoff_label=meta['cutoff_label'] or ('Last Chance進出圏' if round_name=='LCQ予選' else '決勝進出圏'));return meta
 if round_name!='決勝':return meta
 if k in engine.PLATFORM_CUPS and engine.PLATFORM_CUPS[k][4]:
  meta.update(mode='vr',vr_prize=engine.PLATFORM_CUPS[k][4]);return meta
 if k.startswith('victory') or k=='performance':
  meta.update(mode='vr',vr_prize=400 if k=='performance' else (100 if k=='victory_squad_br' and raw.get('prize_boost_rules') else engine.MORE_CUPS[k][4]) if k in engine.MORE_CUPS else 100);return meta
 table=state['prize_each_tables'].get(k,{}).get(r,[])
 if k=='division1' and not raw.get('division_rules'):table=[]
 meta['prizes']=engine.event_prizes(k,table,bool(raw.get('prize_boost_rules')))[:team_count]
 paid=sum(1 for x in meta['prizes'] if x>0)
 if paid:meta.update(cutoff=paid,cutoff_label='賞金圏')
 return meta

def replay(arg):
 # Read-only view of recorded matches. Never simulate or modify the save.
 event_id=arg['id'];round_name=arg['round'];raw=None;pending=False
 for w in event_weeks(event_id):
  for e in w['events']:
   if e['id']==event_id:raw=e;break
  if raw is not None:break
 if raw is None:
  raw=next((e for e in state.get('daily_pending',[]) if e['id']==event_id),None);pending=True
 if raw is None:raise ValueError('大会が見つかりません')
 k=raw['kind'];rd={};segments={}
 if pending:
  rd.update(raw['rounds'])
  if k=='major' and 'Play-In 累計' in rd:
   for i in (1,2):segments['Play-In Day '+str(i)]=('Play-In 累計',1+(i-1)*11,i*11)
  if k.startswith('division') and '予選 累計' in rd:
   for i in (1,2):segments['Day '+str(i)]=('予選 累計',1+(i-1)*11,i*11)
 else:
  rd['決勝']=raw['results']
  if raw['qualifier']:rd['予選']=raw['qualifier']
  if 'stages' in raw:
   st=raw['stages']
   for heat in st['heats']:rd['Heat '+str(heat['heat'])]=heat['results']
   rd['LCQ予選']=st['lcq'];rd['Last Chance']=st['lcl']
  if raw.get('completed_offset') is not None:
   if k=='major':
    for i in (1,2):
     segments['Play-In Day '+str(i)]=('予選',1+(i-1)*11,i*11)
     segments['決勝 Day '+str(i)]=('決勝',1+(i-1)*6,i*6)
   elif k.startswith('division'):
    base='予選' if k=='division1' else '決勝'
    if rd.get(base) and len(rd[base][0]['matches'])==22:
     for i in (1,2):segments['Day '+str(i)]=(base,1+(i-1)*11,i*11)
   elif k=='world':
    for i in (1,2):segments['決勝 Day '+str(i)]=('決勝',1+(i-1)*6,i*6)
 if round_name in segments:
  key,first,last=segments[round_name];rows=rd[key]
 else:
  if round_name not in rd:raise ValueError('このラウンドはまだ開催されていません')
  rows=rd[round_name];first=1;last=max((m[0] for x in rows for m in x['matches']),default=0)
 compact=[]
 for x in rows:
  codes=x.get('tactics','')
  ms=[[m[0]-first+1,m[1],m[2],m[3],m[4],codes[i] if i<len(codes) else ''] for i,m in enumerate(x['matches']) if first<=m[0]<=last]
  if ms:compact.append({'players':x['players'],'matches':ms,'final_rank':x['rank'] if round_name not in segments else None})
 return dict(id=event_id,kind=k,region=raw['region'],round=round_name,matches=max((m[0] for x in compact for m in x['matches']),default=0),first_match=first,knockout=round_name.startswith('Heat ') or round_name=='Last Chance',race_rules=replay_race_rules(raw,round_name,segments,pending,len(compact)),rows=compact)

def advance_days(n):
 global state,_period_cache
 _period_cache=None
 assert isinstance(n,int) and 1<=n<=84
 # Copy mutable state only. Completed event records are never changed by daily_engine.
 candidate=copy.deepcopy({k:v for k,v in state.items() if k!='weeks'})
 candidate['weeks']=list(state['weeks'])
 if candidate['weeks']:
  last=state['weeks'][-1]
  candidate['weeks'][-1]=dict(last,events=list(last['events']))
 daily_engine.advance(candidate,n,previous=state);state=candidate;return summary()
def discard_browser_state():
 global state,_period_cache
 _period_cache=None
 state=None;_week_summary_cache.clear();gc.collect()
def advance_days_browser(n):
 global _period_cache
 _period_cache=None
 # Browser transaction boundary is the verified IndexedDB generation, not a second giant RAM copy.
 # Keep only the aggregate audit baseline; on any failure discard the uncommitted state.
 assert isinstance(n,int) and 1<=n<=84 and state is not None
 fields=('id','total','overseas','lan','vr','wins','events_played')
 previous={'week':state['week'],'weeks':list(state['weeks']),'players':[dict({k:p[k] for k in fields},weekly=list(p['weekly']),by_event=dict(p['by_event']),by_region=dict(p['by_region'])) for p in state['players']]}
 if previous['weeks']:
  last=previous['weeks'][-1];previous['weeks'][-1]=dict(last,events=list(last['events']))
 try:
  daily_engine.advance(state,n,previous=previous,archive_week=archive_week)
  # Only after validation may the starting week's object identity change.
  if state['week']>=4:compact_history(state)
 except Exception:
  discard_browser_state();raise
 finally:del previous
 gc.collect()
def advance(n):
 global state
 assert isinstance(n,int) and 1<=n<=12
 return advance_days(n*7)
def career_command(op,arg,browser=False):
 global _period_cache
 _period_cache=None
 if op=='career_create':career_mode.create(state,arg)
 elif op=='career_plan':career_mode.set_plan(state,arg)
 elif op=='career_delete':career_mode.retire(state,arg)
 else:raise ValueError('unknown career operation')
 career_mode.validate(state)
 return None if browser else summary()
def dispatch(op,arg=None):
 if op in ('career_create','career_plan','career_delete'):return career_command(op,arg)
 if op=='state':return summary()
 if op=='advance':return advance(arg)
 if op=='advance_days':return advance_days(arg)
 if op=='period_ranking':return period_ranking(arg)
 if op=='event_table':return event_table(arg)
 if op=='profile_section':return profile_section(arg)
 if op=='player':return detail(arg)
 if op=='event':return event(arg)
 if op=='replay':return replay(arg)
 if op=='export':return dump()
 if op=='import':return load(arg)
 if op=='reset':return initial()
 raise ValueError('unknown operation')
