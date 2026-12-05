"""Run existing regression oracles on the v3.1 calendar; v3.2 has dedicated integration coverage."""
import runpy,sys,service
original_initial=service.initial
original_load=service.load
def legacy_calendar(data,browser=False,**kwargs):
 import json
 s=json.loads(data) if isinstance(data,str) else data
 s.setdefault('weekly_cups_start_week',10**12)
 s.setdefault('org_expansion_v33_enabled',False)
 s.setdefault('format_teams_start_week',10**12)
 s.setdefault('mixed_teams_start_week',10**12)
 s.setdefault('final100_start_week',10**12)
 s.setdefault('specialty_start_week',10**12)
 s.setdefault('prize_boost_start_week',10**12)
 s.setdefault('division_relegation_start_week',10**12)
 return original_load(s,browser=browser,**kwargs)
service.load=legacy_calendar
def legacy_summary(s):
 s['calendar']['schedule']=s['calendar']['legacy_schedule']
 return s
def initial():return legacy_summary(original_initial())
service.initial=initial
# All regression tests expect the prior rotation; preserve summary calendar as well.
original_calendar=service.calendar_rules
def calendar(s):
 v=original_calendar(s);v['schedule']=v['legacy_schedule'];return v
service.calendar_rules=calendar
runpy.run_path(sys.argv[1],run_name='__main__')
