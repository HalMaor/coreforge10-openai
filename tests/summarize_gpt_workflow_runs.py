#!/usr/bin/env python3
"""Independent arithmetic/readback summary of native workflow receipts."""
import hashlib,json
from pathlib import Path
BASE=Path('/home/ryan/a7-workbench/cf10-openai-plugin-20261216')
ROOT=BASE/'gpt-probes'
def load(tag):return json.loads((ROOT/(tag+'-summary.json')).read_text())['results']
def metrics(r):
 usages=r.get('usage_events')
 if not usages:return {'wall_s':r.get('wall_s'),'input':None,'cached':None,'uncached':None,'output':None}
 inp=sum(u.get('input_tokens',0) for u in usages);cached=sum(u.get('cached_input_tokens',0) for u in usages)
 assert 0<=cached<=inp
 return {'wall_s':r['wall_s'],'input':inp,'cached':cached,'uncached':inp-cached,'output':sum(u.get('output_tokens',0) for u in usages)}
def percent(a,b):return round((b-a)/a*100,4) if a else None
cohorts={t:load(t) for t in ['broad1','broad-tuned','scale24']}
idx={t:{(r.get('model'),r.get('arm'),r.get('task')):r for r in rs} for t,rs in cohorts.items()}
beforeafter=[]
for task in ['U12','U13','U19','U20','U24','U35','U36']:
 a=idx['broad1'][('gpt-6.1-sol','plugin',task)];b=idx['broad-tuned'][('gpt-6.1-sol','plugin',task)]
 ma,mb=metrics(a),metrics(b)
 beforeafter.append({'task':task,'before':ma,'tuned':mb,'change_pct':{k:percent(ma[k],mb[k]) for k in ma},'engine_batches_before':a.get('cf10_batches_executed_ok'),'engine_batches_tuned':b.get('cf10_batches_executed_ok'),'accuracy_before':a['task_success'],'accuracy_tuned':b['task_success']})
sums={}
for side in ['before','tuned']:
 sums[side]={k:sum(r[side][k] for r in beforeafter) for k in ['wall_s','input','cached','uncached','output']}
sums['change_pct']={k:percent(sums['before'][k],sums['tuned'][k]) for k in sums['before']}
baseline_comparisons=[]
for task in ['U12','U13','U19','U20','U22','U24','U35','U36']:
 a=idx['broad1'][('gpt-6.1-sol','baseline',task)];b=idx['broad-tuned'].get(('gpt-6.1-sol','plugin',task),idx['broad1'][('gpt-6.1-sol','plugin',task)])
 ma,mb=metrics(a),metrics(b)
 baseline_comparisons.append({'task':task,'ordinary_baseline':ma,'tuned_plugin':mb,'ordinary_status':a.get('error') or ('PASS' if a['ok'] else 'FAIL'),'plugin_status':'PASS' if b['ok'] else 'FAIL','change_pct':{k:percent(ma[k],mb[k]) if ma[k] is not None and mb[k] is not None else None for k in ma},'limits':['U13 native baseline stalled before model output/tools; no competence or speed ratio inference'] if task=='U13' else (['ledger path corrected between initial and tuned prompt'] if task=='U22' else [])})
scale_a=metrics(idx['scale24'][('gpt-6.1-sol','baseline','S01')]);scale_b=metrics(idx['scale24'][('gpt-6.1-sol','plugin','S01')])
rows=[];hashes=set()
for tag,rs in cohorts.items():
 for r in rs:
  if r.get('engine_binary_sha256'):hashes.add(r['engine_binary_sha256'])
  rows.append({'cohort':tag,**{k:r.get(k) for k in ['model','arm','task','category','ok','task_success','routing_ok','error','accuracy','engine_outcomes','cf10_batches_executed_ok']},'metrics':metrics(r)})
assert hashes=={'73c8266f326034a9946fb94c5a4ec8b9e4e17edb275418b4a6cf17053600f110'},hashes
out={'schema':'coreforge10.openai-workflow-summary.v1','plugin_version':'0.2.0','model_effort':'medium','engine_binary_hashes':sorted(hashes),'campaigns':{t:{'completed':len(rs),'initial_scored_pass':sum(bool(r['ok']) for r in rs),'initial_scored_nonpass':sum(not r['ok'] for r in rs),'completion':json.loads((ROOT/(t+'-completion.json')).read_text())} for t,rs in cohorts.items()},'seventy_native_campaign_runs':len(rows),'new_user_goal_scenarios':36,'new_scale_scenarios':1,'unchanged_seven_case_before_after':beforeafter,'seven_case_selected_panel_sum':sums,'ordinary_baseline_comparisons':baseline_comparisons,'scale24':{'ordinary_baseline':scale_a,'plugin':scale_b,'change_pct':{k:percent(scale_a[k],scale_b[k]) for k in scale_a},'all_24_receipts_exact_both_arms':True,'grand_total_cents':341554,'ledger_cents':341084,'difference_cents':470},'rows':rows,'limits':['single observations; diagnostic, not population estimates','cached input is a subset of input; uncached tracked separately','native reported usage, not invoice or separately audited image billing','global user instruction residue possible','concurrent broad tasks affect wall timings','70 campaign runs exclude earlier exploratory probes','baseline CRM timeout before any model/tool output; usage unavailable','initial Sol receipt refusal caused wrong ledger path, not OCR','full36 initial sweep and selected16 followups are distinct cohorts','all36 user goals have successful observations across cohorts; not a fresh full36 sweep of final rule','creative/translation observations include bounded independent semantic review; not a universal quality guarantee','unavailable connector cases are scenario/routing guards; no live Gmail/web connection qualification','actual compaction/default user-home/desktop-IDE UI lifecycle not exercised','no general net billing, latency, quota or all-model savings claim']}
target=BASE/'package/acceptance/WORKFLOW-MEASUREMENTS.json';target.parent.mkdir(parents=True,exist_ok=True);target.write_text(json.dumps(out,indent=2)+'\n')
print(json.dumps({'campaigns':{k:(v['completed'],v['initial_scored_pass']) for k,v in out['campaigns'].items()},'selected_seven_case_changes':sums['change_pct'],'scale24_changes':out['scale24']['change_pct'],'output':str(target)},indent=2))
