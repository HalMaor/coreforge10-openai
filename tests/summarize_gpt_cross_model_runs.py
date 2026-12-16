#!/usr/bin/env python3
"""Aggregate retained native measurements without model calls or public claims.

Run on Ragnar:
 python3 tests/summarize_gpt_cross_model_runs.py --tags allmodels-v03 other-tag
Optional --planned-jobs JSON: {"tag":[{"model":"...","arm":"plugin","task":"U01"},...]}
Only compact aggregate JSON is written; raw transcripts stay in gpt-probes.
"""
import argparse
import hashlib
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path('/home/ryan/a7-workbench/cf10-openai-plugin-20261216')
MODELS=['gpt-6.3-astra','gpt-6.2-astra','gpt-6.2-sol','gpt-6.1-terra','gpt-6.1-sol','gpt-6-astra','gpt-6-sol','gpt-6-luna','gpt-5.6-luna']
METRICS=['input_tokens','cached_input_tokens','uncached_input_tokens','output_tokens','reasoning_tokens','wall_s']

def number(value):return type(value) in (int,float) and math.isfinite(value) and value>=0

def measurement_row(raw,cohort,source,protocol):
 m=raw['measurement'];events=raw.get('events',[])
 # Turn usage is authoritative when both turn and thread rollups exist. Never
 # add a thread aggregate to its constituent turns.
 usage=[e.get('usage',{}) for e in events if e.get('type')=='turn.completed']
 usage_source='raw_turn.completed'
 if not usage:
  usage=[e.get('usage',{}) for e in events if e.get('type')=='thread.completed']
  usage_source='raw_thread.completed_fallback'
 if not usage:
  usage=m.get('usage_events',[]);usage_source='measurement_usage_events_fallback'
 issues=[]
 if not isinstance(usage,list):
  issues.append('usage_events_not_list');usage=[]
 def token(value):return type(value) is int and value>=0
 def total(key):
  values=[u.get(key) for u in usage if isinstance(u,dict)]
  for index,value in enumerate(values):
   if value is not None and not token(value):issues.append('invalid_token_field:'+key+':event'+str(index)+':'+type(value).__name__)
  return sum(values) if values and all(token(v) for v in values) else None
 inp=total('input_tokens');cached=total('cached_input_tokens');output=total('output_tokens')
 reasoning=[]
 for u in usage:
  if not isinstance(u,dict):reasoning.append(None);continue
  details=u.get('output_tokens_details') or {}
  reasoning.append(u.get('reasoning_output_tokens',u.get('reasoning_tokens',details.get('reasoning_tokens') if isinstance(details,dict) else None)))
 for index,value in enumerate(reasoning):
  if value is not None and not token(value):issues.append('invalid_token_field:reasoning_tokens:event'+str(index)+':'+type(value).__name__)
 reason=sum(reasoning) if reasoning and all(token(x) for x in reasoning) else None
 if cached is not None and inp is not None and cached>inp:issues.append('cached_input_exceeds_input')
 if reason is not None and output is not None and reason>output:issues.append('reasoning_exceeds_output')
 uncached=inp-cached if inp is not None and cached is not None and cached<=inp else None
 wall=m.get('wall_s') if number(m.get('wall_s')) else None
 outcomes=m.get('engine_outcomes') or []
 if not isinstance(outcomes,list):outcomes=[]
 actual=sum(isinstance(o,dict) and o.get('tool')=='cf10_multicore_batch' and o.get('ok') is True and o.get('executed') is True for o in outcomes)
 # Historical measurements can have explicit counters but omit outcome bodies.
 if not outcomes and type(m.get('cf10_batches_executed_ok')) is int:actual=m['cf10_batches_executed_ok']
 transport=sum(isinstance(o,dict) and o.get('transport_status')=='completed' and not o.get('error') for o in outcomes)
 if not outcomes and type(m.get('mcp_transport_completed')) is int:transport=m['mcp_transport_completed']
 expected_route=m.get('expected_route',protocol.get('case_roles',{}).get(m.get('task')))
 routing=m.get('routing_ok')
 if type(routing) is not bool:
  routing=(not outcomes) if expected_route=='direct' else (True if expected_route in ('eligible','conditional') else None)
 success=m.get('task_success')
 if type(success) is not bool:
  a=m.get('accuracy',{})
  success=(a.get('ok') is True and m.get('returncode')==0) if isinstance(a,dict) and 'ok' in a else None
 prompt_sha=m.get('prompt_sha256')
 if not prompt_sha and isinstance(raw.get('task_prompt'),str):prompt_sha=hashlib.sha256(raw['task_prompt'].encode()).hexdigest()
 error=m.get('error');blocked=m.get('attempted') is False or error=='blocked_model_unavailable'
 terminal=('returncode' in m or m.get('harness_terminal') is True or error in ['native_timeout_90s','model_unavailable','blocked_model_unavailable','worker_exception'])
 row=dict(cohort=cohort,model=m['model'],arm=m['arm'],task=m['task'],source_file=source,terminal=terminal,attempted=not blocked and ('returncode' in m or error=='native_timeout_90s'),blocked=blocked,ok=m.get('ok') is True,task_success=success,routing_ok=routing,expected_route=expected_route,error=error,returncode=m.get('returncode'),accuracy_reason=(m.get('accuracy') or {}).get('reason') if isinstance(m.get('accuracy'),dict) else None,prompt_sha256=prompt_sha,actual_cf10_batches_executed_ok=actual,cf10_transport_completed=transport,cf10_outcomes=outcomes,correct_plugin_without_successful_cf10=m['arm']=='plugin' and success is True and actual==0,usage_source=usage_source,usage_event_count=len(usage),input_tokens=inp,cached_input_tokens=cached,uncached_input_tokens=uncached,output_tokens=output,reasoning_tokens=reason,wall_s=wall,data_quality_issues=issues)
 accuracy=m.get('accuracy') if isinstance(m.get('accuracy'),dict) else {}
 row['accuracy_failures']={key:accuracy[key] for key in ['reason','failed_ids','exception_type','rows','checked_records'] if key in accuracy}
 for key in ['checks','receipt_checks']:
  checks=accuracy.get(key)
  if isinstance(checks,dict):row['accuracy_failures']['failed_'+key]=[k for k,v in checks.items() if v is False]
 row['missing_metrics']=[key for key in METRICS if row[key] is None]
 return row

def tally(rows):
 def boolean(key):
  return {'true':sum(r.get(key) is True for r in rows),'false':sum(r.get(key) is False for r in rows),'unknown':sum(type(r.get(key)) is not bool for r in rows)}
 metrics={}
 for key in METRICS:
  known=[r[key] for r in rows if r.get(key) is not None]
  metrics[key]={'known_sum':sum(known) if known else None,'present_records':len(known),'missing_records':len(rows)-len(known)}
 return dict(terminal_records=sum(r['terminal'] for r in rows),native_attempts=sum(r['attempted'] for r in rows),blocked_records=sum(r['blocked'] for r in rows),passed=sum(r['ok'] for r in rows),failed=sum(not r['ok'] for r in rows),task_success=boolean('task_success'),routing=boolean('routing_ok'),actual_cf10_batches_executed_ok=sum(r['actual_cf10_batches_executed_ok'] for r in rows),records_with_actual_cf10_execution=sum(r['actual_cf10_batches_executed_ok']>0 for r in rows),cf10_transport_completed=sum(r['cf10_transport_completed'] for r in rows),correct_plugin_without_successful_cf10=sum(r['correct_plugin_without_successful_cf10'] for r in rows),metrics=metrics)

def matched_pairs(rows):
 groups=defaultdict(dict)
 for r in rows:groups[(r['cohort'],r['model'],r['task'])][r['arm']]=r
 pairs=[];excluded=[]
 for (cohort,model,task),arms in sorted(groups.items()):
  identity=dict(cohort=cohort,model=model,task=task)
  if set(arms)<={'plugin'}:continue
  if 'plugin' not in arms or 'baseline' not in arms:
   excluded.append(dict(**identity,reason='missing_arm'));continue
  b,p=arms['baseline'],arms['plugin']
  if not b.get('prompt_sha256') or not p.get('prompt_sha256'):
   excluded.append(dict(**identity,reason='missing_prompt_sha256'));continue
  if b['prompt_sha256']!=p['prompt_sha256']:
   excluded.append(dict(**identity,reason='prompt_sha256_mismatch'));continue
  pair=dict(**identity,prompt_sha256=b['prompt_sha256'],baseline_ok=b['ok'],plugin_ok=p['ok'],baseline_task_success=b['task_success'],plugin_task_success=p['task_success'],plugin_actual_cf10_batches_executed_ok=p['actual_cf10_batches_executed_ok'])
  pair['measurements']={key:{'baseline':b[key],'plugin':p[key],'plugin_minus_baseline':p[key]-b[key] if b[key] is not None and p[key] is not None else None} for key in METRICS}
  pairs.append(pair)
 return pairs,excluded

def read_json(path):
 try:return json.loads(path.read_text())
 except (ValueError,OSError):return None

def summarize(root,tags,expected_counts=None,planned_jobs=None,models=None):
 expected_counts=expected_counts or {};planned_jobs=planned_jobs or {};models=models or MODELS
 cohorts=[];allrows=[];failures=[];data_issues=[]
 for tag in tags:
  protocol=read_json(root/(tag+'-protocol.json')) or {}
  completion_paths=sorted(root.glob(tag+'*-completion.json'))
  completions=[{'source_file':p.name,'record':read_json(p)} for p in completion_paths if p.name==tag+'-completion.json' or p.name.startswith(tag+'-resume-')]
  rows=[];invalid=[]
  for path in sorted(root.glob(tag+'-*.json')):
   raw=read_json(path)
   if not isinstance(raw,dict) or 'measurement' not in raw:continue
   m=raw['measurement']
   if not isinstance(m,dict) or not all(isinstance(m.get(k),str) for k in ['model','arm','task']):
    invalid.append({'source_file':path.name,'reason':'malformed_measurement_identity'});continue
   if path.name!=tag+'-'+m['model']+'-'+m['task']+'-'+m['arm']+'.json':continue
   row=measurement_row(raw,tag,path.name,protocol);rows.append(row)
   if not row['ok'] or not row['terminal']:
    failures.append({k:row[k] for k in ['cohort','model','arm','task','source_file','terminal','attempted','blocked','error','returncode','task_success','routing_ok','accuracy_reason','accuracy_failures','actual_cf10_batches_executed_ok','cf10_transport_completed']})
   if row['missing_metrics'] or row['data_quality_issues']:
    data_issues.append({k:row[k] for k in ['cohort','model','arm','task','source_file','missing_metrics','data_quality_issues']})
  observed={(r['model'],r['arm'],r['task']) for r in rows}
  planned=planned_jobs.get(tag)
  precise_plan=planned is not None
  if planned is not None:
   plan={(r['model'],r['arm'],r['task']) for r in planned}
  else:
   # Protocols historically omit baseline identities. Plugin grid is exact;
   # additional planned slots remain explicitly unidentified, not guessed.
   plan={(m,'plugin',task) for m in protocol.get('models',[]) for task in protocol.get('case_categories',{})}
  planned_count=expected_counts.get(tag,protocol.get('native_jobs',len(plan) if precise_plan else None))
  missing=[dict(cohort=tag,model=m,arm=a,task=t) for m,a,t in sorted(plan-observed)]
  failures.extend(dict(item,terminal=False,attempted=False,blocked=False,error='planned_job_missing',task_success=None,routing_ok=None) for item in missing)
  failures.extend(dict(item,cohort=tag,error='malformed_raw_measurement') for item in invalid)
  unknown_slots=max(0,planned_count-len(observed)-len(missing)) if type(planned_count) is int else None
  stats=tally(rows)
  model_rows={model:tally([r for r in rows if r['model']==model]) for model in list(dict.fromkeys(models+[r['model'] for r in rows]))}
  for model,stats_m in model_rows.items():
   stats_m['planned_jobs']=sum(m==model for m,_,_ in plan) if precise_plan else None
   stats_m['planned_plugin_jobs']=sum(m==model and a=='plugin' for m,a,_ in plan)
  cohorts.append(dict(tag=tag,planned_jobs=planned_count,completed_records=stats['terminal_records'],observed_records=len(rows),missing_jobs=missing,unidentified_planned_slots=unknown_slots,planned_identity_complete=precise_plan,protocol_present=bool(protocol),complete=type(planned_count) is int and stats['terminal_records']==planned_count and not missing and not unknown_slots,model_ids_expected=models,model_ids_in_protocol=protocol.get('models',[]),model_ids_observed=sorted({r['model'] for r in rows}),models_missing_records=[m for m in models if not any(r['model']==m for r in rows)],per_model=model_rows,per_arm={a:tally([r for r in rows if r['arm']==a]) for a in ['baseline','plugin']},invalid_raw_measurements=invalid,completion_receipts=completions,**stats))
  allrows.extend(rows)
 pairs,excluded=matched_pairs(allrows)
 return dict(schema_version=1,tags=tags,model_ids_expected=models,cohorts=cohorts,overall_record_totals=tally(allrows),matched_pairs=pairs,excluded_pairs=excluded,failure_manifest=failures,data_quality_manifest=data_issues,model_identity_scope='Model IDs identify the requested native CLI model, not independently verified resolved provider model aliases.',accounting_notes=['Cached input is a subset of input. Uncached input=input-cached only when both are known.','Reasoning tokens are a subset of output, never added to output totals.','Known sums exclude missing measurements; missing counts are explicit.','Turn usage takes precedence over thread rollups to avoid double counting.','Successful engine body ok=true AND executed=true is separate from MCP transport completion and final task accuracy.','Correct plugin answers without successful engine execution may be direct work or fallback, not CF10 execution proof.','Matched deltas are plugin minus baseline within the same cohort/model/task and exact prompt SHA only.','No general savings, customer billing, quota, or speed claims are computed.','Without an explicit planned-jobs manifest, historical baseline slots may be unidentified.'])

def self_test():
 rows=[]
 for arm,inp,cache,out,reason,wall in [('baseline',100,40,20,5,5),('plugin',80,50,10,2,7)]:
  raw={'measurement':dict(model='test-model',arm=arm,task='A',ok=True,task_success=True,routing_ok=True,returncode=0,prompt_sha256='same',wall_s=wall),'events':[{'type':'turn.completed','usage':dict(input_tokens=inp,cached_input_tokens=cache,output_tokens=out,reasoning_output_tokens=reason)},{'type':'thread.completed','usage':dict(input_tokens=999,cached_input_tokens=999,output_tokens=999)}]}
  rows.append(measurement_row(raw,'one','raw.json',{}))
 totals=tally(rows)['metrics']
 assert [totals[k]['known_sum'] for k in METRICS]==[180,90,90,30,7,12]
 pairs,excluded=matched_pairs(rows);assert len(pairs)==1 and not excluded
 assert pairs[0]['measurements']['uncached_input_tokens']['plugin_minus_baseline']==-30
 assert pairs[0]['measurements']['wall_s']['plugin_minus_baseline']==2
 changed=dict(rows[1],cohort='two');assert not matched_pairs([rows[0],changed])[0]
 changed=dict(rows[1],prompt_sha256='different');assert not matched_pairs([rows[0],changed])[0]
 missing=measurement_row({'measurement':dict(model='test',arm='plugin',task='B',ok=False,error='native_timeout_90s')},'one','timeout.json',{})
 assert all(missing[k] is None for k in METRICS)
 assert tally([missing])['metrics']['input_tokens']=={'known_sum':None,'present_records':0,'missing_records':1}
 raw={'measurement':dict(model='test',arm='plugin',task='C',ok=True,task_success=True,returncode=0,engine_outcomes=[dict(tool='cf10_multicore_batch',transport_status='completed',ok=False,executed=False)])}
 fallback=measurement_row(raw,'one','fallback.json',{})
 assert fallback['cf10_transport_completed']==1 and fallback['actual_cf10_batches_executed_ok']==0 and fallback['correct_plugin_without_successful_cf10']
 bad=measurement_row({'measurement':dict(model='bad',arm='plugin',task='D',returncode=0,usage_events=[dict(input_tokens=1.5,cached_input_tokens=True,output_tokens=10,reasoning_tokens='2')])},'one','bad.json',{})
 assert bad['input_tokens'] is None and bad['cached_input_tokens'] is None and bad['reasoning_tokens'] is None and len(bad['data_quality_issues'])==3
 import tempfile
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp);(root/'tag-protocol.json').write_text(json.dumps({'models':['test-model'],'native_jobs':2,'case_categories':{'A':'test'}}))
  (root/'tag-test-model-A-plugin.json').write_text(json.dumps({'measurement':dict(model='test-model',arm='plugin',task='A',ok=True,returncode=0)}))
  report=summarize(root,['tag'],planned_jobs={'tag':[dict(model='test-model',arm='plugin',task='A'),dict(model='test-model',arm='baseline',task='A')]},models=['test-model'])
  assert report['cohorts'][0]['planned_identity_complete'] and report['cohorts'][0]['unidentified_planned_slots']==0
  assert report['failure_manifest'][0]['error']=='planned_job_missing'
 print('PASS independent arithmetic: input180 cached90 uncached90 output30 reasoning-subset7 wall12; exact pairs, missing data, transport/fallback separation')

def main():
 ap=argparse.ArgumentParser(description=__doc__)
 ap.add_argument('--tags',nargs='+');ap.add_argument('--root',type=Path,default=BASE/'gpt-probes')
 ap.add_argument('--output',type=Path,default=Path(__file__).resolve().parents[1]/'acceptance/CROSS-MODEL-MEASUREMENTS.json')
 ap.add_argument('--expected-count',action='append',default=[],metavar='TAG=COUNT');ap.add_argument('--planned-jobs',type=Path)
 ap.add_argument('--models',nargs='+',default=MODELS);ap.add_argument('--self-test',action='store_true')
 args=ap.parse_args()
 if args.self_test:self_test();return
 if not args.tags:ap.error('--tags required unless --self-test')
 for tag in args.tags:
  if not re.fullmatch('[A-Za-z0-9_.-]+',tag):ap.error('Invalid tag')
 counts={'allmodels-v03':351}
 for item in args.expected_count:
  tag,sep,value=item.partition('=')
  if not sep or not value.isdigit():ap.error('--expected-count requires TAG=nonnegative_integer')
  counts[tag]=int(value)
 planned=read_json(args.planned_jobs) if args.planned_jobs else {}
 if args.planned_jobs and not isinstance(planned,dict):ap.error('Invalid planned-jobs JSON mapping')
 result=summarize(args.root,args.tags,counts,planned,args.models)
 args.output.parent.mkdir(parents=True,exist_ok=True);args.output.write_text(json.dumps(result,ensure_ascii=False,separators=(',',':'))+'\n')
 print(json.dumps({'output':str(args.output),'cohorts':len(result['cohorts']),'terminal_records':result['overall_record_totals']['terminal_records'],'failure_records':len(result['failure_manifest']),'matched_pairs':len(result['matched_pairs'])}))

if __name__=='__main__':main()
